"""Multi-round orchestrator and vertical slice (EOS-012; v2 §10, §11, §16, §17).

Wires Worker -> Deterministic Evaluator -> Selection -> Policy-gated Mutation -> next Population
-> Final Synthesizer, under a Budget Guard and State Machine, persisting trace + checkpoints.

Guarantees:
- No holdout access anywhere (there is no holdout parameter/field; REQ-EVAL-005).
- Eliminated (failed) candidates are never reintroduced into the next population.
- Budget hard limits raise HardStop (REQ-BUDGET-004).
- Deterministic in Replay/Fake mode; Live mode is opt-in (real adapter + real sandbox).
"""

from __future__ import annotations

from typing import Any

from eos.agents.worker import WorkerRuntime
from eos.evaluators.deterministic import DeterministicEvaluator
from eos.evolution.selection import CandidateEvaluation, select
from eos.orchestration.synthesizer import FinalSynthesizer
from eos.policies.engine import PolicyEngine
from eos.schemas.agent import AgentProfile, AgentRole, ContextPolicy, ModelSpec, PromptSpec
from eos.schemas.common import MutationType
from eos.schemas.evolution import MutationProposal, RoundState
from eos.schemas.strategy import StrategyGenome
from eos.schemas.trace import TraceEvent

from .budget_guard import BudgetGuard
from .state_machine import State, StateMachine


class Orchestrator:
    def __init__(self, adapter, sandbox_runner, store, runner_id: str, *, now: str = "1970-01-01T00:00:00Z") -> None:
        self.adapter = adapter
        self.sandbox_runner = sandbox_runner
        self.store = store
        self.runner_id = runner_id
        self.now = now
        self.evaluator = DeterministicEvaluator(sandbox_runner, runner_id)
        self.policy = PolicyEngine()

    # --- helpers ------------------------------------------------------------

    def _worker_profile(self, genome: StrategyGenome, model_id: str) -> AgentProfile:
        return AgentProfile(
            profile_id=f"wp-{genome.genome_id}",
            role=AgentRole(role_id="worker", name="Worker"),
            prompt=PromptSpec(prompt_id="wp", version="1", template="t"),
            model=ModelSpec(
                provider="opencode",
                model_id=model_id,
                adapter_mode=self.adapter.mode,
                generation_parameters={"prompt_version": genome.prompt_versions.get("worker", "base")},
            ),
            context_policy=ContextPolicy(consumer="worker"),
        )

    def _evaluate(self, task, genomes, public_suite, private_suite, public_examples, guard, run_id, round_index, model_id):
        worker = WorkerRuntime(self.adapter)
        evals: list[CandidateEvaluation] = []
        for genome in genomes:
            profile = self._worker_profile(genome, model_id)
            candidate, run = worker.run(task, profile, strategy_id=genome.genome_id, public_examples=public_examples)
            guard.charge(
                input_tokens=run.input_tokens, output_tokens=run.output_tokens,
                requests=run.request_count, retries=run.retry_count,
            )
            public = self.evaluator.evaluate_public(candidate, public_suite, task.public_suite_ref)
            private = self.evaluator.evaluate_private(candidate, private_suite)
            hard_fail = public.failed_count > 0 or private.failed_count > 0
            evals.append(CandidateEvaluation(
                strategy_id=genome.genome_id, genome=genome, code=candidate.code,
                private_passed=private.passed_count, private_failed=private.failed_count,
                failure_categories=private.failure_categories, hard_requirement_failed=hard_fail,
            ))
            self.store.append_trace(TraceEvent(
                event_id=f"{run_id}-r{round_index}-{genome.genome_id}", experiment_id="exp",
                run_id=run_id, round_id=str(round_index), status="evaluated", timestamp=self.now,
                input_tokens=run.input_tokens, output_tokens=run.output_tokens,
                candidate_hash=candidate.candidate_hash, adapter_mode=run.adapter_mode,
            ))
        return evals

    def _propose(self, parent: StrategyGenome, index: int, round_index: int) -> MutationProposal:
        return MutationProposal(
            proposal_id=f"mp-{parent.genome_id}-r{round_index}-{index}",
            parent_genome_id=parent.genome_id,
            mutation_type=MutationType.PROMPT_VARIABLE,
            field_path="prompt_versions.worker",
            proposed_value=f"v{round_index}-{index}",
        )

    def _next_population(self, selection, evals, round_index, failed_ids) -> list[StrategyGenome]:
        by_id = {e.strategy_id: e for e in evals}
        survivors: list[StrategyGenome] = []
        for sid in (selection.elite_id, selection.diversity_survivor_id):
            if sid and sid not in failed_ids:
                survivors.append(by_id[sid].genome)

        parent_eval = by_id.get(selection.mutation_parent_id)
        children: list[StrategyGenome] = []
        children_target = max(0, 3 - len(survivors))
        if parent_eval:
            for i in range(children_target):
                proposal = self._propose(parent_eval.genome, i, round_index)
                decision, child, lineage = self.policy.apply(proposal, parent_eval.genome, round_index)
                if child is not None:
                    children.append(child)
                    self.store.put_record("lineage", child.genome_id, lineage)

        # Never reintroduce an eliminated/failed candidate.
        nxt = [g for g in (survivors + children) if g.genome_id not in failed_ids]
        return nxt[:3]

    def _save_checkpoint(self, run_id, round_index, next_population, failed_ids, guard) -> None:
        self.store.put_record("checkpoint", run_id, {
            "round_index": round_index,
            "population": [g.model_dump() for g in next_population],
            "failed_ids": sorted(failed_ids),
            "budget": guard.snapshot(),
        })

    # --- run / resume -------------------------------------------------------

    def run(self, manifest, task, genomes, *, public_suite, private_suite, public_examples="",
            run_id="run1", max_rounds=None, _state: dict | None = None):
        profile = manifest.budget_profile
        if _state is not None:
            guard = BudgetGuard.from_snapshot(profile, _state["budget"])
            population = [StrategyGenome.model_validate(g) for g in _state["population"]]
            failed_ids: set[str] = set(_state["failed_ids"])
            start_round = _state["round_index"] + 1
        else:
            guard = BudgetGuard(profile)
            population = list(genomes)
            failed_ids = set()
            start_round = 0
        cap = max_rounds if max_rounds is not None else profile.max_rounds

        sm = StateMachine(State.INIT_RUN)
        last: tuple | None = None
        for r in range(start_round, cap):
            guard.start_round()
            if sm.state == State.INIT_RUN:
                sm.to(State.GENERATE_STRATEGIES)
            sm.to(State.EXECUTE_WORKERS)
            evals = self._evaluate(task, population, public_suite, private_suite, public_examples,
                                   guard, run_id, r, manifest.model_id)
            for step in (State.RUN_PUBLIC_TESTS, State.RUN_PRIVATE_TESTS, State.DETERMINISTIC_EVALUATE, State.SELECT):
                sm.to(step)
            selection = select(evals)
            failed_ids |= set(selection.eliminated_ids)
            last = (evals, selection)

            early = not selection.all_failed and all(
                e.private_failed == 0 and not e.hard_requirement_failed for e in evals
            )
            next_population = [] if early else self._next_population(selection, evals, r, failed_ids)
            self._save_checkpoint(run_id, r, next_population, failed_ids, guard)
            self.store.save_round_state(RoundState(
                run_id=run_id, round_index=r, state=sm.state.value, created_at=self.now,
                budget_spent=guard.snapshot(),
            ))
            if early or not next_population:
                break
            for step in (State.PROPOSE_MUTATION, State.POLICY_VALIDATE, State.BUILD_NEXT_POPULATION):
                sm.to(step)
            population = next_population

        if last is None:
            raise RuntimeError("no rounds executed")
        evals, selection = last
        sm.to(State.FINAL_SYNTHESIS)
        final = FinalSynthesizer().synthesize(
            run_id, evals, selection,
            lineage_summary={"failed_ids": sorted(failed_ids)},
            budget_snapshot=guard.snapshot(),
        )
        sm.to(State.RUN_COMPLETE)
        self.store.put_record("final_result", run_id, final)
        return final

    def resume(self, manifest, task, *, public_suite, private_suite, public_examples="",
               run_id="run1", max_rounds=None):
        checkpoint = self.store.get_record("checkpoint", run_id)
        if checkpoint is None:
            raise RuntimeError(f"no checkpoint for run {run_id!r}")
        return self.run(
            manifest, task, [], public_suite=public_suite, private_suite=private_suite,
            public_examples=public_examples, run_id=run_id, max_rounds=max_rounds,
            _state={
                "budget": checkpoint["budget"],
                "population": checkpoint["population"],
                "failed_ids": checkpoint["failed_ids"],
                "round_index": checkpoint["round_index"],
            },
        )
