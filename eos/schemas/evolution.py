"""Evolution decision schemas: mutation proposal, policy decision, lineage, round state (v2 §9-§11, §16).

A MutationProposal names a legal ``MutationType`` and the single genome field it targets;
the field must match ``MUTATION_FIELD_MAP`` (v2 §9.5). A PolicyDecision defaults to
*deny* (REQ-SEC-007) — the Policy Engine (EOS-011) is the only approver.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, model_validator

from .common import MUTATION_FIELD_MAP, EosModel, FrozenModel, MutationType


class MutationProposal(FrozenModel):
    """An LLM-proposed mutation (v2 §9.5, §11.9). Legality is enforced structurally here; the
    Policy Engine still approves/denies at apply time (REQ-EVO-010)."""

    proposal_id: str
    parent_genome_id: str
    mutation_type: MutationType
    field_path: str
    proposed_value: Any = None
    rationale: str | None = None

    @model_validator(mode="after")
    def _field_matches_type(self) -> "MutationProposal":
        expected = MUTATION_FIELD_MAP[self.mutation_type]
        # field_path may be the field itself or a dotted sub-path into it (e.g. prompt_versions.k).
        head = self.field_path.split(".", 1)[0]
        if head != expected:
            raise ValueError(
                f"mutation_type {self.mutation_type.value} may only target "
                f"'{expected}', not '{self.field_path}' (v2 §9.5)"
            )
        return self


class PolicyDecision(FrozenModel):
    """The Policy Engine's ruling on a proposal (v2 §11.10). Defaults to deny (REQ-SEC-007)."""

    decision_id: str
    proposal_id: str
    approved: bool = False
    reason: str
    validated_against: list[str] = Field(default_factory=list)


class EvolutionDecision(FrozenModel):
    """The per-round selection outcome (v2 §10)."""

    decision_id: str
    round_index: int
    elite_strategy_id: str | None = None
    diversity_survivor_id: str | None = None
    mutation_child_ids: list[str] = Field(default_factory=list)
    eliminated_ids: list[str] = Field(default_factory=list)
    rationale: str | None = None


class LineageRecord(FrozenModel):
    """Parent/child provenance for a genome (v2 §11.9, §14)."""

    lineage_id: str
    child_genome_id: str
    parent_genome_ids: list[str] = Field(default_factory=list)
    mutation_proposal_id: str | None = None
    policy_decision_id: str | None = None
    round_index: int


class RoundState(EosModel):
    """A checkpointable round state node (v2 §16)."""

    run_id: str
    round_index: int
    state: str
    population_id: str | None = None
    budget_spent: dict[str, Any] = Field(default_factory=dict)
    created_at: str
