"""Strategy schemas: genome, strategy, population (v2 §9).

The evolution individual is the ExecutionStrategy (D-005). Only ``StrategyGenome`` is
agent-mutable, and only via the allowlisted fields in ``AGENT_MUTABLE_FIELDS`` (v2 §9.5).
``genome_id`` and ``parent_genome_ids`` are lineage identity and are never agent-mutable.
"""

from __future__ import annotations

from typing import Any, ClassVar

from pydantic import Field, field_validator

from .common import (
    FIXED_POPULATION_SIZE,
    EosModel,
    FrozenModel,
    compute_content_hash,
)


class StrategyGenome(EosModel):
    """Mutable strategy configuration (v2 §9.2).

    Agent-mutable only through ``AGENT_MUTABLE_FIELDS``. Identity fields (``genome_id``,
    ``parent_genome_ids``) are excluded from that set and must not be changed by a mutation.
    """

    genome_id: str
    parent_genome_ids: list[str] = Field(default_factory=list)
    role_set: list[str] = Field(default_factory=list)
    prompt_versions: dict[str, str] = Field(default_factory=dict)
    context_policy: str | None = None
    task_decomposition: list[str] = Field(default_factory=list)
    workflow_steps: list[str] = Field(default_factory=list)
    revision_policy: str | None = None
    generation_parameters: dict[str, Any] = Field(default_factory=dict)
    model_assignments: dict[str, str] = Field(default_factory=dict)

    # The only fields a policy-approved mutation may touch (v2 §9.5; mirrors MUTATION_FIELD_MAP).
    AGENT_MUTABLE_FIELDS: ClassVar[frozenset[str]] = frozenset(
        {
            "role_set",
            "prompt_versions",
            "context_policy",
            "task_decomposition",
            "workflow_steps",
            "revision_policy",
            "generation_parameters",
            "model_assignments",
        }
    )

    def lineage_hash(self) -> str:
        """Content hash excluding identity fields — stable across re-id, used for lineage/version."""
        payload = self.model_dump(mode="json")
        payload.pop("genome_id", None)
        payload.pop("parent_genome_ids", None)
        return compute_content_hash(payload)


class ExecutionStrategy(EosModel):
    """The evolution individual (v2 §9.1, D-005)."""

    strategy_id: str
    genome: StrategyGenome
    generation: int = 0

    @field_validator("generation")
    @classmethod
    def _non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("generation must be >= 0")
        return v


class Population(EosModel):
    """A round's population of strategy ids (v2 §9.4). Fixed size 3 in the MVP."""

    population_id: str
    round_index: int
    members: list[str] = Field(default_factory=list)
    population_size: int = FIXED_POPULATION_SIZE

    @field_validator("population_size")
    @classmethod
    def _positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("population_size must be positive")
        return v

    @field_validator("round_index")
    @classmethod
    def _round_non_negative(cls, v: int) -> int:
        if v < 0:
            raise ValueError("round_index must be >= 0")
        return v
