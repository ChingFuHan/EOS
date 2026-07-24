"""Result schemas: final synthesis and offline holdout evaluation (v2 §11.11, §11.12).

FinalResult has no field referencing the sealed holdout — the Final Synthesizer must not
read it (REQ-EVAL-005). OfflineEvaluationResult is the ONLY schema that references holdout data.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, field_validator, model_validator

from .common import FrozenModel


class FinalResult(FrozenModel):
    """Final synthesizer output (v2 §11.11). Deterministic-evidence-driven; no holdout access."""

    final_answer: str
    selected_candidate_id: str
    confidence: float | None = None
    deterministic_evidence: dict[str, Any] = Field(default_factory=dict)
    supporting_candidates: list[str] = Field(default_factory=list)
    rejected_candidates: list[str] = Field(default_factory=list)
    unresolved_issues: list[str] = Field(default_factory=list)
    known_risks: list[str] = Field(default_factory=list)
    budget_summary: dict[str, Any] = Field(default_factory=dict)
    lineage_summary: dict[str, Any] = Field(default_factory=dict)

    @field_validator("confidence")
    @classmethod
    def _unit_interval(cls, v: float | None) -> float | None:
        if v is not None and not (0.0 <= v <= 1.0):
            raise ValueError("confidence must be within [0, 1]")
        return v


class OfflineEvaluationResult(FrozenModel):
    """Offline holdout benchmark result (v2 §11.12). Produced only by the Offline Evaluator,
    which runs in a separate process/permission boundary (REQ-EVAL-006)."""

    offline_result_id: str
    experiment_id: str
    holdout_suite_ref: str
    passed_count: int = 0
    failed_count: int = 0
    total_count: int = 0
    pass_rate: float = 0.0
    confidence_interval: tuple[float, float] | None = None

    @field_validator("pass_rate")
    @classmethod
    def _rate_unit(cls, v: float) -> float:
        if not (0.0 <= v <= 1.0):
            raise ValueError("pass_rate must be within [0, 1]")
        return v

    @model_validator(mode="after")
    def _ci_ordered(self) -> "OfflineEvaluationResult":
        if self.confidence_interval is not None:
            lo, hi = self.confidence_interval
            if lo > hi:
                raise ValueError("confidence_interval lower bound must be <= upper bound")
        return self
