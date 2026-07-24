"""EOS-010: anonymization, order randomization, no identity leak, no single aggregate score."""

from __future__ import annotations

import json
import random

from eos.evaluators import (
    AnonymizedCandidate,
    BlindJudge,
    anonymize,
    build_judge_messages,
    parse_judge_result,
    run_blind_judge,
)
from eos.providers import FakeAdapter
from eos.schemas import Candidate, JudgeResult, PrivateTestResult, PublicTestResult

TASK = "Return the input unchanged."

JUDGE_JSON = json.dumps({
    "pairwise_preferences": [{"preferred": "A", "over": "B", "reason": "clearer"}],
    "readability_notes": {"A": "clean"},
    "risk_notes": {"B": "edge cases"},
    "mutation_suggestions": ["decompose the task"],
    "score": 9,  # must be dropped — no single aggregate score allowed
})


def _entries():
    out = []
    for cid, code in [("cand-1", "def solve(x): return x"),
                      ("cand-2", "def solve(x): return x*1"),
                      ("cand-3", "def solve(x): return int(x)")]:
        out.append((
            Candidate(candidate_id=cid, strategy_id=f"strat-{cid}", agent_run_id=f"ar-{cid}", code=code),
            PublicTestResult(candidate_id=cid, suite_ref="pub", passed_count=3, total_count=3),
            PrivateTestResult(candidate_id=cid, passed_count=3),
        ))
    return out


def test_anonymize_strips_identity_fields():
    anon, mapping = anonymize(_entries(), random.Random(0))
    for a in anon:
        fields = set(AnonymizedCandidate.model_fields)
        assert "candidate_id" not in fields and "strategy_id" not in fields and "agent_run_id" not in fields
        assert a.label in {"A", "B", "C"}
    assert set(mapping) == {"A", "B", "C"}


def test_judge_messages_contain_no_identity():
    anon, _ = anonymize(_entries(), random.Random(0))
    blob = "\n".join(m.content for m in build_judge_messages(TASK, anon))
    for leak in ("cand-1", "cand-2", "strat-", "ar-", "opencode", "big-pickle"):
        assert leak not in blob


def test_order_randomization_is_seeded_and_varies():
    a0 = [a.code for a in anonymize(_entries(), random.Random(0))[0]]
    a0_again = [a.code for a in anonymize(_entries(), random.Random(0))[0]]
    a1 = [a.code for a in anonymize(_entries(), random.Random(1))[0]]
    assert a0 == a0_again          # deterministic for a fixed seed
    # at least one seed permutes away from input order
    input_order = [e[0].code for e in _entries()]
    assert a0 != input_order or a1 != input_order


def test_parse_drops_single_aggregate_score():
    result = parse_judge_result(JUDGE_JSON)
    assert isinstance(result, JudgeResult)
    assert not hasattr(result, "score")
    assert "score" not in result.model_dump()
    assert result.pairwise_preferences[0]["preferred"] == "A"


def test_judge_result_has_no_score_field():
    assert "score" not in JudgeResult.model_fields  # structurally impossible (REQ-EVAL-009)


def test_run_blind_judge_end_to_end():
    adapter = FakeAdapter(lambda req: JUDGE_JSON)
    result, mapping = run_blind_judge(adapter, TASK, _entries(), random.Random(3))
    assert result.mutation_suggestions == ["decompose the task"]
    assert set(mapping) == {"A", "B", "C"}
    assert "score" not in result.model_dump()
