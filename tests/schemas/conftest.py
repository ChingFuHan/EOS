"""Shared fixtures for schema tests: one valid instance of every core model."""

from __future__ import annotations

import pytest

from eos.schemas import (
    AgentProfile,
    AgentRole,
    AgentRun,
    BudgetProfile,
    Candidate,
    ContextPolicy,
    EvolutionDecision,
    ExecutionStrategy,
    ExperimentDraft,
    FinalResult,
    JudgeResult,
    LineageRecord,
    ModelCapability,
    ModelSpec,
    MutationProposal,
    MutationType,
    OfflineEvaluationResult,
    Population,
    PolicyDecision,
    PromptSpec,
    PrivateTestResult,
    PublicTestResult,
    ResolvedExperimentManifest,
    RoundState,
    StrategyGenome,
    Task,
    TestRunnerSpec,
    TestSuiteSpec,
    TraceEvent,
)

_NOW = "2026-07-24T00:00:00Z"


def build_samples() -> dict[type, object]:
    budget = BudgetProfile(
        profile_id="medium_v1",
        max_total_tokens=40000,
        max_requests=8,
        max_wall_clock_seconds=180,
        max_retries=2,
        max_rounds=3,
        max_population_size=3,
    )
    capability = ModelCapability()
    runner = TestRunnerSpec(runner_id="python_pytest_pure_function_v1", runtime_profile_id="py311_v1")
    role = AgentRole(role_id="worker", name="Worker")
    prompt = PromptSpec(prompt_id="pr1", version="1", template="solve {x}", variables={"x": "1"})
    model = ModelSpec(provider="opencode", model_id="big-pickle")
    ctx = ContextPolicy(consumer="worker")
    genome = StrategyGenome(genome_id="g1")

    samples: dict[type, object] = {
        ExperimentDraft: ExperimentDraft(
            experiment_name="exp",
            desired_provider="opencode",
            desired_model_id="big-pickle",
            task_set_ref="ts1",
            budget_profile_ref="medium_v1",
        ),
        BudgetProfile: budget,
        ModelCapability: capability,
        ResolvedExperimentManifest: ResolvedExperimentManifest(
            experiment_id="exp1",
            provider="opencode",
            model_id="big-pickle",
            capability_snapshot=capability,
            availability_snapshot_at=_NOW,
            free_only_verified=True,
            task_set_hash="tsh",
            runtime_hash="rth",
            sandbox_backend="wsl2-ubuntu",
            budget_profile=budget,
            repetition_count=3,
            created_at=_NOW,
            sealed_at=_NOW,
        ),
        TestRunnerSpec: runner,
        TestSuiteSpec: TestSuiteSpec(
            context="runtime",
            public_suite_ref="pub",
            in_loop_private_suite_ref="priv",
            runner_id="python_pytest_pure_function_v1",
            runtime_version="3.11.9",
        ),
        Task: Task(
            task_id="t1",
            prompt="add two numbers",
            public_suite_ref="pub",
            in_loop_private_suite_ref="priv",
            test_runner=runner,
            entrypoint="solve",
        ),
        AgentRole: role,
        PromptSpec: prompt,
        ModelSpec: model,
        ContextPolicy: ctx,
        AgentProfile: AgentProfile(
            profile_id="ap1", role=role, prompt=prompt, model=model, context_policy=ctx
        ),
        AgentRun: AgentRun(agent_run_id="ar1", strategy_id="s1", adapter_mode="live"),
        Candidate: Candidate(
            candidate_id="c1", strategy_id="s1", agent_run_id="ar1", code="def solve(x):\n    return x"
        ),
        PublicTestResult: PublicTestResult(candidate_id="c1", suite_ref="pub", passed_count=1, total_count=1),
        PrivateTestResult: PrivateTestResult(candidate_id="c1", passed_count=1),
        JudgeResult: JudgeResult(judge_run_id="j1"),
        StrategyGenome: genome,
        ExecutionStrategy: ExecutionStrategy(strategy_id="s1", genome=genome),
        Population: Population(population_id="pop1", round_index=0, members=["s1"]),
        MutationProposal: MutationProposal(
            proposal_id="m1",
            parent_genome_id="g1",
            mutation_type=MutationType.PROMPT_VARIABLE,
            field_path="prompt_versions.worker",
            proposed_value="2",
        ),
        PolicyDecision: PolicyDecision(decision_id="pd1", proposal_id="m1", reason="test"),
        EvolutionDecision: EvolutionDecision(decision_id="ed1", round_index=0),
        LineageRecord: LineageRecord(
            lineage_id="l1", child_genome_id="g2", parent_genome_ids=["g1"], round_index=0
        ),
        RoundState: RoundState(run_id="run1", round_index=0, state="INIT_RUN", created_at=_NOW),
        FinalResult: FinalResult(final_answer="42", selected_candidate_id="c1", confidence=0.9),
        OfflineEvaluationResult: OfflineEvaluationResult(
            offline_result_id="o1",
            experiment_id="exp1",
            holdout_suite_ref="hold",
            passed_count=1,
            total_count=1,
            pass_rate=1.0,
        ),
        TraceEvent: TraceEvent(
            event_id="ev1", experiment_id="exp1", run_id="run1", status="ok", timestamp=_NOW
        ),
    }
    return samples


@pytest.fixture
def samples() -> dict[type, object]:
    return build_samples()
