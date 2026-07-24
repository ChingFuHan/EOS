"""EOS-012: end-to-end vertical slice — determinism/replay, budget hard stop, resume,
no holdout access, failed candidate not reintroduced."""

from __future__ import annotations

import pytest

from eos.cli.demo import (
    NOW,
    RUNNER_ID,
    build_manifest,
    demo_genomes,
    demo_task,
    model_responder,
    run_demo,
    sandbox_responder,
)
from eos.core import HardStop, Orchestrator
from eos.core.orchestrator import Orchestrator as Orch
from eos.evolution import CandidateEvaluation, select
from eos.providers import FakeAdapter, ModelAdapter, ModelRequest, ReplayAdapter
from eos.sandbox import FakeSandboxBackend, SandboxRunner, load_default_budget_profiles, load_default_runner_registry
from eos.schemas import (
    BudgetProfile,
    ModelCapability,
    ResolvedExperimentManifest,
    StrategyGenome,
)
from eos.storage import TraceStore

CORRECT = "def solve(x):\n    return x"


# --- deterministic vertical slice completes with the correct answer ---------

def test_vertical_slice_produces_correct_answer():
    final, store = run_demo(max_rounds=3)
    assert final.final_answer == CORRECT
    assert final.confidence == 1.0
    assert final.selected_candidate_id  # a real winner
    # final result persisted
    assert store.get_record("final_result", "demo")["final_answer"] == CORRECT


def test_vertical_slice_is_deterministic():
    a, _ = run_demo(max_rounds=3, run_id="a")
    b, _ = run_demo(max_rounds=3, run_id="b")
    # ignore run-id-independent content
    da, db = a.model_dump(), b.model_dump()
    assert da["final_answer"] == db["final_answer"]
    assert da["deterministic_evidence"] == db["deterministic_evidence"]


# --- e2e replay: record fake responses, replay them, identical result -------

class _RecordingAdapter(ModelAdapter):
    def __init__(self, inner):
        super().__init__(inner.config)
        self.inner = inner
        self.pairs = []

    def generate(self, request):
        response = self.inner.generate(request)
        self.pairs.append((request, response))
        return response

    def probe(self):
        return self.inner.probe()

    def healthcheck(self):
        return self.inner.healthcheck()


def _run_with_adapter(adapter, run_id):
    store = TraceStore()
    sandbox = SandboxRunner(load_default_runner_registry(), FakeSandboxBackend(sandbox_responder))
    orch = Orch(adapter, sandbox, store, RUNNER_ID, now=NOW)
    return orch.run(build_manifest(), demo_task(), demo_genomes(),
                    public_suite={"t.py": "p"}, private_suite={"t.py": "p"}, run_id=run_id)


def test_replay_matches_recorded_run():
    recorder = _RecordingAdapter(FakeAdapter(model_responder))
    recorded_final = _run_with_adapter(recorder, "rec")
    replay = ReplayAdapter.from_pairs(recorder.pairs)
    replay_final = _run_with_adapter(replay, "replay")
    assert replay_final.final_answer == recorded_final.final_answer == CORRECT


# --- budget hard stop -------------------------------------------------------

def _tiny_budget_manifest(max_requests=1):
    return ResolvedExperimentManifest(
        experiment_id="e", provider="opencode", model_id="big-pickle",
        capability_snapshot=ModelCapability(), availability_snapshot_at=NOW, free_only_verified=True,
        task_set_hash="h", runtime_hash="r", sandbox_backend="fake",
        budget_profile=BudgetProfile(profile_id="tiny", max_total_tokens=100000, max_requests=max_requests,
                                     max_wall_clock_seconds=100000, max_retries=5, max_rounds=5,
                                     max_population_size=3),
        repetition_count=1, created_at=NOW, sealed_at=NOW,
    )


def test_budget_hard_stop_on_requests():
    store = TraceStore()
    sandbox = SandboxRunner(load_default_runner_registry(), FakeSandboxBackend(sandbox_responder))
    orch = Orch(FakeAdapter(model_responder), sandbox, store, RUNNER_ID, now=NOW)
    with pytest.raises(HardStop):
        orch.run(_tiny_budget_manifest(max_requests=1), demo_task(), demo_genomes(),
                 public_suite={"t.py": "p"}, private_suite={"t.py": "p"}, run_id="bud")


# --- resume -----------------------------------------------------------------

def test_resume_completes_the_run():
    store = TraceStore()
    orch = Orchestrator(FakeAdapter(model_responder),
                        SandboxRunner(load_default_runner_registry(), FakeSandboxBackend(sandbox_responder)),
                        store, RUNNER_ID, now=NOW)
    manifest = build_manifest()
    task = demo_task()
    # Run only round 0 (all-failed), then resume to completion.
    partial = orch.run(manifest, task, demo_genomes(),
                       public_suite={"t.py": "p"}, private_suite={"t.py": "p"},
                       run_id="res", max_rounds=1)
    assert partial.final_answer != CORRECT  # not solved yet after 1 round
    resumed = orch.resume(manifest, task, public_suite={"t.py": "p"}, private_suite={"t.py": "p"},
                          run_id="res", max_rounds=3)
    assert resumed.final_answer == CORRECT


# --- no holdout access ------------------------------------------------------

def test_no_holdout_anywhere():
    final, store = run_demo(max_rounds=3, run_id="noholdout")
    assert "holdout" not in final.model_dump_json().lower()
    assert not any("holdout" in f.lower() for f in type(demo_task()).model_fields)
    assert "holdout" not in build_manifest().model_dump_json().lower()
    # orchestrator.run has no holdout parameter
    assert "holdout" not in Orch.run.__code__.co_varnames


# --- failed candidate not reintroduced --------------------------------------

def test_eliminated_candidate_not_in_next_population():
    store = TraceStore()
    orch = Orchestrator(FakeAdapter(model_responder),
                        SandboxRunner(load_default_runner_registry(), FakeSandboxBackend(sandbox_responder)),
                        store, RUNNER_ID, now=NOW)
    g_good = StrategyGenome(genome_id="good", prompt_versions={"worker": "v1"})
    g_bad = StrategyGenome(genome_id="bad")
    evals = [
        CandidateEvaluation(strategy_id="good", genome=g_good, code=CORRECT, private_passed=3),
        CandidateEvaluation(strategy_id="bad", genome=g_bad, code="def solve(x): return None",
                            private_passed=0, private_failed=1, hard_requirement_failed=True),
    ]
    selection = select(evals)
    failed = set(selection.eliminated_ids)
    assert "bad" in failed
    nxt = orch._next_population(selection, evals, round_index=0, failed_ids=failed)
    assert all(g.genome_id != "bad" for g in nxt)  # never reintroduced
