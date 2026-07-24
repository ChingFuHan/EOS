"""Agent-facing schemas: role, prompt, model, context policy, profile, run record (v2 §11, §13).

The ContextPolicy encodes the visibility matrix (v2 §13): only the OFFLINE consumer may
see holdout source/result, and no non-worker may read private test source (REQ-DATA-010).
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator, model_validator

from .common import AdapterMode, CandidateVisibility, ConsumerRole, EosModel, FrozenModel


class AgentRole(FrozenModel):
    """A named role in a strategy (v2 §11)."""

    role_id: str
    name: str
    description: str | None = None


class PromptSpec(FrozenModel):
    """Versioned prompt template (v2 §11.5, §15 prompt_hash)."""

    prompt_id: str
    version: str
    template: str
    variables: dict[str, str] = Field(default_factory=dict)

    def prompt_hash(self) -> str:
        return self.content_hash()


class ModelSpec(FrozenModel):
    """Model assignment for an agent (v2 §11.4). Live mode forbids implicit response cache."""

    provider: str
    model_id: str
    adapter_mode: AdapterMode = AdapterMode.LIVE
    generation_parameters: dict[str, Any] = Field(default_factory=dict)
    allow_response_cache: bool = False

    @model_validator(mode="after")
    def _live_no_cache(self) -> "ModelSpec":
        if self.adapter_mode == AdapterMode.LIVE and self.allow_response_cache:
            raise ValueError("live adapter mode must not allow response cache (REQ-DATA-008)")
        return self


class ContextPolicy(FrozenModel):
    """Per-consumer visibility policy (v2 §13, REQ-DATA-010)."""

    consumer: ConsumerRole
    can_see_requirement: bool = True
    can_see_public_tests: bool = True
    other_candidate_visibility: CandidateVisibility = CandidateVisibility.NONE
    can_see_agent_identity: bool = False
    can_see_private_summary: bool = False
    can_see_private_source: bool = False
    can_see_holdout_source: bool = False
    can_see_holdout_result: bool = False

    @model_validator(mode="after")
    def _enforce_matrix(self) -> "ContextPolicy":
        # Private test source is never visible to anyone (v2 §13 row "Private test source").
        if self.can_see_private_source:
            raise ValueError("private test source must never be visible (REQ-EVAL-004)")
        # Only the offline evaluator may see holdout source/result (v2 §13, REQ-EVAL-005/006).
        if self.consumer != ConsumerRole.OFFLINE and (
            self.can_see_holdout_source or self.can_see_holdout_result
        ):
            raise ValueError("only the offline evaluator may see holdout data (REQ-EVAL-005/006)")
        # The judge must not know agent identity (v2 §11.8, §13).
        if self.consumer == ConsumerRole.JUDGE and self.can_see_agent_identity:
            raise ValueError("the in-loop judge must not know agent identity (REQ-EVAL-009)")
        return self


class AgentProfile(FrozenModel):
    """Bundle of role + prompt + model + context policy (v2 §14)."""

    profile_id: str
    role: AgentRole
    prompt: PromptSpec
    model: ModelSpec
    context_policy: ContextPolicy


class AgentRun(EosModel):
    """A single agent invocation record with usage accounting (v2 §14, §15)."""

    agent_run_id: str
    strategy_id: str
    profile_id: str | None = None
    adapter_mode: AdapterMode
    input_tokens: int = 0
    output_tokens: int = 0
    request_count: int = 0
    retry_count: int = 0
    latency_seconds: float = 0.0
    status: str = "created"

    @field_validator(
        "input_tokens", "output_tokens", "request_count", "retry_count"
    )
    @classmethod
    def _non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("usage counters must be >= 0")
        return v

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens
