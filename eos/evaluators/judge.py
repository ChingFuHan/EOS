"""Blind in-loop judge (EOS-010; v2 §11.8).

The judge sees only anonymized candidates (label + code + count summaries), in randomized order,
with no candidate/strategy id, no provider, and no agent identity (REQ-EVAL-009). It emits a
structured multi-dimensional ``JudgeResult`` and never a single aggregate score — any ``score``
key in the model output is dropped, and ``JudgeResult`` has no field to hold one. It never reads
holdout data (REQ-EVAL-010).
"""

from __future__ import annotations

import json
import random
from typing import Any

from eos.providers.base import Message, ModelRequest
from eos.schemas.candidate import Candidate, PrivateTestResult, PublicTestResult
from eos.schemas.candidate import JudgeResult
from eos.schemas.common import FrozenModel

_ALLOWED_JUDGE_FIELDS = {
    "pairwise_preferences",
    "readability_notes",
    "risk_notes",
    "mutation_suggestions",
}


class AnonymizedCandidate(FrozenModel):
    """A candidate as the judge sees it: a label + code + count summaries. No identity fields."""

    label: str
    code: str
    public_summary: dict[str, int]
    private_summary: dict[str, Any]


def anonymize(
    entries: list[tuple[Candidate, PublicTestResult, PrivateTestResult]],
    rng: random.Random,
) -> tuple[list[AnonymizedCandidate], dict[str, str]]:
    """Shuffle order, assign labels A/B/C..., strip identity. Returns (anon, label->candidate_id)."""
    order = list(entries)
    rng.shuffle(order)
    anon: list[AnonymizedCandidate] = []
    mapping: dict[str, str] = {}
    for index, (candidate, public, private) in enumerate(order):
        label = chr(ord("A") + index)
        mapping[label] = candidate.candidate_id  # kept by the caller, never given to the judge
        anon.append(
            AnonymizedCandidate(
                label=label,
                code=candidate.code,
                public_summary={
                    "passed": public.passed_count,
                    "failed": public.failed_count,
                    "total": public.total_count,
                },
                private_summary={
                    "passed": private.passed_count,
                    "failed": private.failed_count,
                    "failure_categories": [c.value for c in private.failure_categories],
                },
            )
        )
    return anon, mapping


def build_judge_messages(task_prompt: str, anon: list[AnonymizedCandidate]) -> list[Message]:
    blocks = []
    for candidate in anon:
        blocks.append(
            f"Candidate {candidate.label}:\n```python\n{candidate.code}\n```\n"
            f"public={candidate.public_summary} private={candidate.private_summary}"
        )
    user = (
        f"Problem:\n{task_prompt}\n\n"
        + "\n\n".join(blocks)
        + "\n\nReturn JSON with keys: pairwise_preferences (list of "
        "{preferred, over, reason}), readability_notes (label->note), risk_notes (label->note), "
        "mutation_suggestions (list). Do NOT return any single overall score."
    )
    return [
        Message(role="system", content="You are a blind code judge. You do not know who wrote each candidate."),
        Message(role="user", content=user),
    ]


def parse_judge_result(text: str, judge_run_id: str = "judge") -> JudgeResult:
    try:
        data = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        data = {}
    filtered = {k: v for k, v in data.items() if k in _ALLOWED_JUDGE_FIELDS}  # drops e.g. 'score'
    return JudgeResult(judge_run_id=judge_run_id, **filtered)


class BlindJudge:
    """Runs the blind judge over anonymized candidates."""

    def __init__(self, adapter) -> None:
        self.adapter = adapter

    def judge(self, task_prompt: str, anon: list[AnonymizedCandidate], model_id: str = "big-pickle") -> JudgeResult:
        messages = build_judge_messages(task_prompt, anon)
        response = self.adapter.generate(ModelRequest(model_id=model_id, messages=messages))
        return parse_judge_result(response.text)


def run_blind_judge(
    adapter,
    task_prompt: str,
    entries: list[tuple[Candidate, PublicTestResult, PrivateTestResult]],
    rng: random.Random,
) -> tuple[JudgeResult, dict[str, str]]:
    anon, mapping = anonymize(entries, rng)
    result = BlindJudge(adapter).judge(task_prompt, anon)
    return result, mapping
