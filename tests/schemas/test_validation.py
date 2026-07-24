"""Validators encode non-relaxable rules; each must reject the illegal case (fail-closed)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from eos.schemas import (
    BudgetProfile,
    Candidate,
    ContextPolicy,
    ModelSpec,
    MutationProposal,
    MutationType,
    PolicyDecision,
    ResolvedExperimentManifest,
    ModelCapability,
    TestRunnerSpec,
    TestSuiteSpec,
    TraceEvent,
    AdapterMode,
)


def test_budget_limits_must_be_positive():
    with pytest.raises(ValidationError):
        BudgetProfile(
            profile_id="x", max_total_tokens=0, max_requests=1,
            max_wall_clock_seconds=1, max_retries=0, max_rounds=1, max_population_size=1,
        )


def test_live_mode_forbids_response_cache():
    # REQ-DATA-008
    with pytest.raises(ValidationError):
        ModelSpec(provider="opencode", model_id="big-pickle",
                  adapter_mode=AdapterMode.LIVE, allow_response_cache=True)
    # replay may cache
    ModelSpec(provider="opencode", model_id="big-pickle",
              adapter_mode=AdapterMode.REPLAY, allow_response_cache=True)


def test_runner_id_rejects_shell_strings():
    # REQ-SEC-001/002
    with pytest.raises(ValidationError):
        TestRunnerSpec(runner_id="pytest; rm -rf /", runtime_profile_id="p")
    with pytest.raises(ValidationError):
        TestRunnerSpec(runner_id="a && b", runtime_profile_id="p")
    TestRunnerSpec(runner_id="python_pytest_pure_function_v1", runtime_profile_id="p")


def test_runtime_suite_forbids_holdout_ref():
    # REQ-EVAL-007: sealed holdout ref only in the offline manifest
    with pytest.raises(ValidationError):
        TestSuiteSpec(
            context="runtime", runner_id="python_pytest_pure_function_v1",
            runtime_version="3.11.9", sealed_holdout_suite_ref="hold",
        )
    # offline context allows it
    TestSuiteSpec(
        context="offline", runner_id="python_pytest_pure_function_v1",
        runtime_version="3.11.9", sealed_holdout_suite_ref="hold",
    )


def test_context_policy_holdout_only_offline():
    # REQ-EVAL-005/006
    with pytest.raises(ValidationError):
        ContextPolicy(consumer="worker", can_see_holdout_result=True)
    with pytest.raises(ValidationError):
        ContextPolicy(consumer="judge", can_see_holdout_source=True)
    ContextPolicy(consumer="offline", can_see_holdout_source=True, can_see_holdout_result=True)


def test_context_policy_never_exposes_private_source():
    # REQ-EVAL-004
    with pytest.raises(ValidationError):
        ContextPolicy(consumer="offline", can_see_private_source=True)


def test_judge_cannot_know_agent_identity():
    # REQ-EVAL-009
    with pytest.raises(ValidationError):
        ContextPolicy(consumer="judge", can_see_agent_identity=True)


def test_candidate_is_always_untrusted():
    # REQ-SEC-009
    with pytest.raises(ValidationError):
        Candidate(candidate_id="c", strategy_id="s", agent_run_id="a", code="x", untrusted=False)
    c = Candidate(candidate_id="c", strategy_id="s", agent_run_id="a", code="def f():\n    return 1")
    assert c.untrusted is True
    assert c.candidate_hash is not None  # auto-filled


def test_mutation_type_must_match_target_field():
    # v2 §9.5 allowlist mapping
    with pytest.raises(ValidationError):
        MutationProposal(
            proposal_id="m", parent_genome_id="g",
            mutation_type=MutationType.PROMPT_VARIABLE, field_path="model_assignments.worker",
        )
    MutationProposal(
        proposal_id="m", parent_genome_id="g",
        mutation_type=MutationType.MODEL_ASSIGNMENT, field_path="model_assignments.worker",
    )


def test_policy_decision_defaults_to_deny():
    # REQ-SEC-007
    d = PolicyDecision(decision_id="d", proposal_id="m", reason="unspecified")
    assert d.approved is False


def test_sealed_manifest_requires_free_only_verified():
    # REQ-SEC-011 / REQ-DATA-004
    with pytest.raises(ValidationError):
        ResolvedExperimentManifest(
            experiment_id="e", provider="opencode", model_id="big-pickle",
            capability_snapshot=ModelCapability(), availability_snapshot_at="t",
            free_only_verified=False, task_set_hash="h", runtime_hash="r",
            sandbox_backend="wsl2-ubuntu",
            budget_profile=BudgetProfile(
                profile_id="m", max_total_tokens=1, max_requests=1, max_wall_clock_seconds=1,
                max_retries=0, max_rounds=1, max_population_size=1,
            ),
            repetition_count=1, created_at="t", sealed_at="t",
        )


def test_trace_rejects_secret_keys():
    # REQ-SEC-010 / REQ-DATA-006
    with pytest.raises(ValidationError):
        TraceEvent(
            event_id="e", experiment_id="x", run_id="r", status="ok", timestamp="t",
            quota_metadata={"api_key": "sk-123"},
        )
    # a clean trace is fine
    TraceEvent(event_id="e", experiment_id="x", run_id="r", status="ok", timestamp="t",
               generation_parameters={"temperature": 0.2})
