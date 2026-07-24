"""Candidate and evaluation-result schemas (v2 §5, §9.3, §11.5, §11.8).

A Candidate is always untrusted (REQ-SEC-009). PrivateTestResult carries only a limited
summary — never test source, assertions, hidden IO, or holdout data (REQ-EVAL-003/004).
JudgeResult carries no single aggregate score (REQ-EVAL-009); ``extra='forbid'`` blocks
anyone from smuggling a ``score`` field in.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, field_validator, model_validator

from .common import EosModel, FailureCategory, FrozenModel


class Candidate(FrozenModel):
    """Worker-produced candidate code, marked untrusted (v2 §11.5, REQ-SEC-009)."""

    candidate_id: str
    strategy_id: str
    agent_run_id: str
    code: str
    language: str = "python"
    untrusted: Literal[True] = True
    candidate_hash: str | None = None

    @model_validator(mode="after")
    def _fill_hash(self) -> "Candidate":
        if self.candidate_hash is None:
            # frozen model: set via object.__setattr__ during post-validation.
            object.__setattr__(
                self, "candidate_hash", self.__class__._hash_code(self.code, self.language)
            )
        return self

    @staticmethod
    def _hash_code(code: str, language: str) -> str:
        from .common import compute_content_hash

        return compute_content_hash({"code": code, "language": language})


class PublicTestResult(FrozenModel):
    """Public test outcome (worker-visible, v2 §5.1). May include per-case detail."""

    candidate_id: str
    suite_ref: str
    passed_count: int = 0
    failed_count: int = 0
    total_count: int = 0
    details: list[dict[str, Any]] = Field(default_factory=list)

    @field_validator("passed_count", "failed_count", "total_count")
    @classmethod
    def _non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("counts must be >= 0")
        return v


class PrivateTestResult(FrozenModel):
    """In-loop private test summary ONLY (v2 §5.2, REQ-EVAL-003/004).

    Deliberately has no field for test source, assertions, hidden input/output, or holdout.
    """

    candidate_id: str
    passed_count: int = 0
    failed_count: int = 0
    failure_categories: list[FailureCategory] = Field(default_factory=list)
    resource_violations: list[str] = Field(default_factory=list)

    @field_validator("passed_count", "failed_count")
    @classmethod
    def _non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("counts must be >= 0")
        return v


class JudgeResult(FrozenModel):
    """Blind judge output (v2 §11.8). Anonymized, multi-dimensional, no single aggregate score."""

    judge_run_id: str
    pairwise_preferences: list[dict[str, Any]] = Field(default_factory=list)
    readability_notes: dict[str, str] = Field(default_factory=dict)
    risk_notes: dict[str, str] = Field(default_factory=dict)
    mutation_suggestions: list[str] = Field(default_factory=list)
    # NOTE: no `score` / `total` field by design (REQ-EVAL-009); extra='forbid' blocks additions.
