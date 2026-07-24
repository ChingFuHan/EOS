"""Trace event schema (v2 §15).

Carries every required trace field. Secrets must never be written to the trace
(REQ-SEC-010 / REQ-DATA-006). Full redaction is the trace store's job (EOS-007); this
schema provides a structural guard that rejects obvious secret-bearing metadata keys.
"""

from __future__ import annotations

from typing import Any, ClassVar

from pydantic import Field, model_validator

from .common import AdapterMode, FrozenModel

_SECRET_KEYS = {"api_key", "apikey", "secret", "password", "authorization", "bearer", "token"}


def _scan_for_secret_keys(mapping: dict[str, Any], where: str) -> None:
    for key in mapping:
        if key.strip().lower() in _SECRET_KEYS:
            raise ValueError(f"secret-like key '{key}' is not allowed in trace {where} (REQ-SEC-010)")


class TraceEvent(FrozenModel):
    """A single append-only trace record (v2 §15)."""

    FORBIDDEN_SECRET_KEYS: ClassVar[frozenset[str]] = frozenset(_SECRET_KEYS)

    # identity
    event_id: str
    experiment_id: str
    run_id: str
    round_id: str | None = None
    parent_event_ids: list[str] = Field(default_factory=list)
    # provenance
    provider: str | None = None
    model_id: str | None = None
    model_version: str | None = None
    model_fingerprint: str | None = None
    availability_snapshot_at: str | None = None
    prompt_version: str | None = None
    prompt_hash: str | None = None
    config_hash: str | None = None
    context_hash: str | None = None
    generation_parameters: dict[str, Any] = Field(default_factory=dict)
    random_seed: int | None = None
    adapter_mode: AdapterMode | None = None
    # usage
    input_tokens: int | None = None
    output_tokens: int | None = None
    request_count: int | None = None
    retry_count: int | None = None
    latency: float | None = None
    monetary_cost: float | None = None
    quota_metadata: dict[str, Any] = Field(default_factory=dict)
    # linkage
    candidate_hash: str | None = None
    policy_decision_ref: str | None = None
    lineage_ref: str | None = None
    # outcome
    status: str
    error: str | None = None
    timestamp: str

    @model_validator(mode="after")
    def _no_secret_keys(self) -> "TraceEvent":
        _scan_for_secret_keys(self.generation_parameters, "generation_parameters")
        _scan_for_secret_keys(self.quota_metadata, "quota_metadata")
        return self
