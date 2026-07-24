"""Deterministic vertical-slice demo (EOS-012).

Builds a sealed manifest (resolver over a fake transport), then runs the orchestrator with the
Fake model adapter + Fake (non-executing) sandbox backend so the whole slice runs deterministically
in test/replay mode — no network, no credentials, no untrusted code execution. Live mode is opt-in
by substituting a live adapter + a real sandbox backend.
"""

from __future__ import annotations

from eos.core.orchestrator import Orchestrator
from eos.core.resolver import resolve_experiment
from eos.providers import FakeAdapter, ModelRequest
from eos.providers.opencode import HttpResponse, OpenCodeAdapter
from eos.sandbox import FakeSandboxBackend, SandboxResult, SandboxRunner, load_default_budget_profiles, load_default_runner_registry
from eos.schemas import ExperimentDraft, StrategyGenome, Task, TestRunnerSpec
from eos.storage import TraceStore

NOW = "2026-07-24T00:00:00Z"
RUNNER_ID = "python_pytest_pure_function_v1"
CORRECT = "def solve(x):\n    return x"
BUGGY = "def solve(x):\n    return None"

_FREE_ENTRY = {
    "id": "big-pickle", "version": "bp-1", "fingerprint": "fp-1",
    "pricing": {"free": True}, "capabilities": {"seed": True, "token_usage": True},
}


def _resolver_transport(method, url, headers, body):
    if url.endswith("/models"):
        return HttpResponse(status_code=200, json_body={"data": [_FREE_ENTRY]})
    return HttpResponse(status_code=404)


def model_responder(request: ModelRequest) -> str:
    # A worker whose genome carries a mutated prompt version writes correct code; base writes a bug.
    version = request.generation_parameters.get("prompt_version", "base")
    code = CORRECT if version != "base" else BUGGY
    return f"```python\n{code}\n```"


def sandbox_responder(command, files) -> SandboxResult:
    code = files.get("candidate.py", "")
    stdout = "3 passed" if "return x" in code else "1 failed, 2 passed"
    return SandboxResult(backend="fake", exit_code=0, stdout=stdout)


def build_manifest(budget_ref: str = "large_v1", now: str = NOW):
    draft = ExperimentDraft(
        experiment_name="demo", desired_provider="opencode", desired_model_id="big-pickle",
        task_set_ref="ts", budget_profile_ref=budget_ref,
    )
    adapter = OpenCodeAdapter(api_key="demo-key", transport=_resolver_transport)
    return resolve_experiment(
        draft, adapter, load_default_budget_profiles(),
        sandbox_backend="fake", runtime_hash="rt", task_set_hash="tsh", now=now,
    )


def demo_task() -> Task:
    return Task(
        task_id="t1", prompt="Return the input unchanged.",
        public_suite_ref="pub", in_loop_private_suite_ref="priv",
        test_runner=TestRunnerSpec(runner_id=RUNNER_ID, runtime_profile_id="py311_v1"),
        entrypoint="solve",
    )


def demo_genomes() -> list[StrategyGenome]:
    return [StrategyGenome(genome_id=f"g{i}") for i in (1, 2, 3)]


def build_orchestrator(store: TraceStore, adapter=None, now: str = NOW) -> Orchestrator:
    adapter = adapter or FakeAdapter(model_responder)
    sandbox_runner = SandboxRunner(load_default_runner_registry(), FakeSandboxBackend(sandbox_responder))
    return Orchestrator(adapter, sandbox_runner, store, RUNNER_ID, now=now)


def run_demo(store: TraceStore | None = None, run_id: str = "demo", max_rounds: int | None = None):
    store = store or TraceStore()
    manifest = build_manifest()
    orch = build_orchestrator(store)
    final = orch.run(
        manifest, demo_task(), demo_genomes(),
        public_suite={"test_pub.py": "pub"}, private_suite={"test_priv.py": "priv"},
        run_id=run_id, max_rounds=max_rounds,
    )
    return final, store
