"""Experiment lifecycle schemas: draft, budget, capability, sealed manifest (v2 §6, §7).

Lifecycle: ExperimentDraft (mutable, pre-seal) -> Resolve -> ResolvedExperimentManifest
(immutable / sealed). Sealed manifests carry no ``sealed_holdout_suite_ref`` (REQ-EVAL-007);
that reference exists only in the offline evaluation manifest.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator

from .common import EosModel, FrozenModel


class BudgetProfile(FrozenModel):
    """Immutable equal-budget profile (v2 §7.1). All limits are hard (REQ-BUDGET-004)."""

    profile_id: str
    max_total_tokens: int
    max_requests: int
    max_wall_clock_seconds: int
    max_retries: int
    max_rounds: int
    max_population_size: int

    @field_validator(
        "max_total_tokens",
        "max_requests",
        "max_wall_clock_seconds",
        "max_rounds",
        "max_population_size",
    )
    @classmethod
    def _positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("budget limits must be positive")
        return v

    @field_validator("max_retries")
    @classmethod
    def _non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("max_retries must be >= 0")
        return v


class ExperimentDraft(EosModel):
    """Human/CLI-authored draft (v2 §6.1). Editable until resolved & sealed."""

    experiment_name: str
    desired_provider: str
    desired_model_id: str
    free_only: bool = True
    task_set_ref: str
    budget_profile_ref: str
    repetition_count: int = 3
    requested_capabilities: list[str] = Field(default_factory=list)

    @field_validator("repetition_count")
    @classmethod
    def _rep_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("repetition_count must be positive")
        return v


class ModelCapability(FrozenModel):
    """Capability probe snapshot (v2 §8, §11.4). ``None`` means 'unavailable', never assumed."""

    supports_seed: bool | None = None
    supports_structured_output: bool | None = None
    supports_tool_calling: bool | None = None
    reports_token_usage: bool | None = None
    fingerprint_available: bool | None = None
    raw: dict[str, Any] = Field(default_factory=dict)

    def unavailable_fields(self) -> list[str]:
        """Names of capability flags that were not determinable (recorded as unavailable)."""
        return [
            name
            for name in (
                "supports_seed",
                "supports_structured_output",
                "supports_tool_calling",
                "reports_token_usage",
                "fingerprint_available",
            )
            if getattr(self, name) is None
        ]


class ResolvedExperimentManifest(FrozenModel):
    """Sealed, immutable experiment manifest (v2 §6.3, REQ-DATA-004).

    Must NOT contain a sealed holdout reference (REQ-EVAL-007) — the field does not exist here.
    """

    experiment_id: str
    provider: str
    model_id: str
    model_version: str | None = None
    model_fingerprint: str | None = None
    capability_snapshot: ModelCapability
    unavailable_capabilities: list[str] = Field(default_factory=list)
    availability_snapshot_at: str
    pricing_snapshot: dict[str, Any] | None = None
    free_only_verified: bool
    task_set_hash: str
    runtime_hash: str
    sandbox_backend: str
    budget_profile: BudgetProfile
    baselines: list[str] = Field(default_factory=list)
    repetition_count: int
    created_at: str
    sealed_at: str

    @field_validator("free_only_verified")
    @classmethod
    def _free_only_required(cls, v: bool) -> bool:
        # A sealed manifest that failed the free-only check must not exist (REQ-SEC-011).
        if v is not True:
            raise ValueError("sealed manifest requires free_only_verified is True")
        return v
