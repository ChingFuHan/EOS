"""EOS-011: fixed selection algorithm, elimination, all-failed fallback, population stays 3."""

from __future__ import annotations

from eos.evolution import CandidateEvaluation, build_next_population, select
from eos.schemas import StrategyGenome

G1 = StrategyGenome(genome_id="g1")
G2 = StrategyGenome(genome_id="g2")
G3 = StrategyGenome(genome_id="g3")

CODE = {
    "g1": "def solve(x): return x",
    "g2": "def solve(x):\n    y = 0\n    for i in range(x):\n        y += i\n    return y",
    "g3": "def solve(x): return x + 1",
}


def _ev(sid, genome, passed, failed=0, **kw):
    return CandidateEvaluation(
        strategy_id=sid, genome=genome, code=CODE[genome.genome_id],
        private_passed=passed, private_failed=failed, **kw,
    )


def test_elite_is_best_private_pass_count():
    result = select([_ev("s1", G1, 3), _ev("s2", G2, 2), _ev("s3", G3, 1)])
    assert result.elite_id == "s1"
    assert result.mutation_parent_id == "s1"
    assert result.diversity_survivor_id in {"s2", "s3"}
    assert result.all_failed is False
    assert result.children_needed == 1
    assert result.ranking == ["s1", "s2", "s3"]


def test_security_violator_is_eliminated_even_if_high_pass():
    result = select([
        _ev("s1", G1, 9, security_violation=True),   # highest pass but malicious
        _ev("s2", G2, 2),
        _ev("s3", G3, 1),
    ])
    assert "s1" in result.eliminated_ids
    assert result.elite_id == "s2"


def test_hard_requirement_failure_is_eliminated():
    result = select([
        _ev("s1", G1, 3, hard_requirement_failed=True),
        _ev("s2", G2, 2),
        _ev("s3", G3, 1),
    ])
    assert "s1" in result.eliminated_ids
    assert result.elite_id == "s2"


def test_all_failed_fallback_keeps_fewest_failures_and_two_children():
    result = select([
        _ev("s1", G1, 0, failed=5, hard_requirement_failed=True),
        _ev("s2", G2, 0, failed=2, hard_requirement_failed=True),
        _ev("s3", G3, 0, failed=9, hard_requirement_failed=True),
    ])
    assert result.all_failed is True
    assert result.elite_id == "s2"          # fewest failures
    assert result.children_needed == 2


def test_next_population_is_always_three_normal():
    result = select([_ev("s1", G1, 3), _ev("s2", G2, 2), _ev("s3", G3, 1)])
    pop = build_next_population("pop1", 1, result, child_ids=["child-1"])
    assert pop.population_size == 3
    assert len(pop.members) == 3
    assert "s1" in pop.members and "child-1" in pop.members


def test_next_population_is_always_three_all_failed():
    result = select([
        _ev("s1", G1, 0, failed=1, hard_requirement_failed=True),
        _ev("s2", G2, 0, failed=2, hard_requirement_failed=True),
        _ev("s3", G3, 0, failed=3, hard_requirement_failed=True),
    ])
    pop = build_next_population("pop1", 1, result, child_ids=["child-1", "child-2"])
    assert len(pop.members) == 3
