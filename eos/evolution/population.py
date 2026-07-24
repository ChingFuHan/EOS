"""Next-population construction (EOS-011; v2 §9.4, §10 step 7).

The MVP population is fixed at 3: Elite + Diversity Survivor + 1 mutation child (normal), or the
kept candidate + 2 mutation children (all-failed fallback).
"""

from __future__ import annotations

from eos.schemas.common import FIXED_POPULATION_SIZE
from eos.schemas.strategy import Population

from .selection import SelectionResult


def build_next_population(
    population_id: str,
    round_index: int,
    selection: SelectionResult,
    child_ids: list[str],
) -> Population:
    members: list[str] = []
    if selection.elite_id:
        members.append(selection.elite_id)
    if selection.diversity_survivor_id:
        members.append(selection.diversity_survivor_id)
    members.extend(child_ids)

    if len(members) != FIXED_POPULATION_SIZE:
        raise ValueError(
            f"next population must have exactly {FIXED_POPULATION_SIZE} members, got {len(members)}: {members}"
        )
    return Population(
        population_id=population_id,
        round_index=round_index,
        members=members,
        population_size=FIXED_POPULATION_SIZE,
    )
