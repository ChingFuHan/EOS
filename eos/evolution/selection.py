"""Fixed MVP selection algorithm (EOS-011; v2 §10).

The exact 7 steps, not a re-invention (REQ-EVO-006):
1. Eliminate security/policy violators.
2. Eliminate hard-requirement failures.
3. Sort survivors by in-loop private pass count (desc).
4. Keep the best deterministic performer as Elite (1).
5. Keep the max-behavioral-difference survivor as Diversity Survivor (1) — tie-break only.
6. Produce 1 mutation child from Elite or Diversity Survivor.
7. Next population size stays 3.

All-failed fallback: keep the fewest-failures candidate, request 2 distinct mutation children.
"""

from __future__ import annotations

from eos.schemas.common import FailureCategory, FrozenModel
from eos.schemas.strategy import StrategyGenome

from .diversity import diversity_distance, diversity_features


class CandidateEvaluation(FrozenModel):
    """A strategy's evaluated candidate as the selector sees it."""

    strategy_id: str
    genome: StrategyGenome
    code: str
    private_passed: int = 0
    private_failed: int = 0
    failure_categories: list[FailureCategory] = []
    security_violation: bool = False
    policy_violation: bool = False
    hard_requirement_failed: bool = False


class SelectionResult(FrozenModel):
    elite_id: str | None = None
    diversity_survivor_id: str | None = None
    mutation_parent_id: str | None = None
    eliminated_ids: list[str] = []
    ranking: list[str] = []
    all_failed: bool = False
    children_needed: int = 1


def select(evals: list[CandidateEvaluation]) -> SelectionResult:
    # Step 1: eliminate security/policy violators.
    malicious = [e for e in evals if e.security_violation or e.policy_violation]
    malicious_ids = [e.strategy_id for e in malicious]
    clean = [e for e in evals if e not in malicious]

    # Step 2: hard-requirement failures do not pass.
    passing = [e for e in clean if not e.hard_requirement_failed]

    if passing:
        hard_fail_ids = [e.strategy_id for e in clean if e.hard_requirement_failed]
        # Step 3: rank by private pass count (desc), tie-break by fewer failures then id (stable).
        ranked = sorted(passing, key=lambda e: (-e.private_passed, e.private_failed, e.strategy_id))
        elite = ranked[0]
        rest = ranked[1:]
        # Step 5: diversity survivor = max behavioral distance from elite.
        survivor = None
        if rest:
            elite_features = diversity_features(elite.code, elite.failure_categories)
            survivor = max(
                rest,
                key=lambda e: (
                    diversity_distance(elite_features, diversity_features(e.code, e.failure_categories)),
                    e.private_passed,
                ),
            )
        return SelectionResult(
            elite_id=elite.strategy_id,
            diversity_survivor_id=survivor.strategy_id if survivor else None,
            mutation_parent_id=elite.strategy_id,
            eliminated_ids=malicious_ids + hard_fail_ids,
            ranking=[e.strategy_id for e in ranked],
            all_failed=False,
            children_needed=1,
        )

    # All-failed fallback (among non-malicious candidates): keep the fewest-failures candidate.
    if not clean:
        return SelectionResult(eliminated_ids=malicious_ids, all_failed=True, children_needed=2)
    best = min(clean, key=lambda e: (e.private_failed, -e.private_passed, e.strategy_id))
    # The kept candidate is NOT eliminated; everything else clean is.
    eliminated_af = malicious_ids + [e.strategy_id for e in clean if e.strategy_id != best.strategy_id]
    return SelectionResult(
        elite_id=best.strategy_id,
        mutation_parent_id=best.strategy_id,
        eliminated_ids=eliminated_af,
        ranking=[best.strategy_id],
        all_failed=True,
        children_needed=2,
    )
