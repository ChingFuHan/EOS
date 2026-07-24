"""Mutation application (EOS-011; v2 §9.5).

Produces a child genome by applying an approved proposal to exactly one allowlisted field. Never
touches identity fields except to set the child's own ``genome_id`` and ``parent_genome_ids``
(lineage). This function assumes the proposal has already been approved by the Policy Engine.
"""

from __future__ import annotations

from eos.schemas.common import compute_content_hash
from eos.schemas.evolution import MutationProposal
from eos.schemas.strategy import StrategyGenome


class MutationApplicationError(Exception):
    """Raised when an (approved) proposal cannot be structurally applied."""


def apply_mutation(parent: StrategyGenome, proposal: MutationProposal) -> StrategyGenome:
    head, _, sub = proposal.field_path.partition(".")
    if head not in StrategyGenome.AGENT_MUTABLE_FIELDS:
        raise MutationApplicationError(f"field {head!r} is not agent-mutable")

    data = parent.model_dump()
    if sub:
        target = data.get(head)
        if not isinstance(target, dict):
            raise MutationApplicationError(f"cannot set sub-path on non-dict field {head!r}")
        target = dict(target)
        target[sub] = proposal.proposed_value
        data[head] = target
    else:
        data[head] = proposal.proposed_value

    # Lineage identity: derive a fresh child id from the mutated content; record the parent.
    identity = {k: v for k, v in data.items() if k not in ("genome_id", "parent_genome_ids")}
    data["genome_id"] = "g-" + compute_content_hash(identity)[:12]
    data["parent_genome_ids"] = [parent.genome_id]
    return StrategyGenome.model_validate(data)
