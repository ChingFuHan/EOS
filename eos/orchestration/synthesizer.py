"""Final synthesizer (EOS-012; v2 §11.11).

Builds the FinalResult from the last round's deterministic evidence and selection. It has no
access to the sealed holdout (REQ-EVAL-005): there is no holdout parameter or field here. Failed
candidates are surfaced as rejected, never as the final answer (they are not reintroduced).
"""

from __future__ import annotations

from typing import Any

from eos.evolution.selection import CandidateEvaluation, SelectionResult
from eos.schemas.result import FinalResult


class FinalSynthesizer:
    def synthesize(
        self,
        run_id: str,
        evals: list[CandidateEvaluation],
        selection: SelectionResult,
        lineage_summary: dict[str, Any],
        budget_snapshot: dict[str, Any],
    ) -> FinalResult:
        by_id = {e.strategy_id: e for e in evals}
        selected = by_id.get(selection.elite_id) if selection.elite_id else None
        if selected is None:
            # Degenerate: nothing selectable — return an explicit non-answer.
            return FinalResult(
                final_answer="",
                selected_candidate_id="",
                confidence=0.0,
                deterministic_evidence={"reason": "no selectable candidate"},
                rejected_candidates=[e.strategy_id for e in evals],
                unresolved_issues=["all candidates failed or were eliminated"],
                budget_summary=budget_snapshot,
                lineage_summary=lineage_summary,
            )

        supporting = [sid for sid in (selection.elite_id, selection.diversity_survivor_id) if sid]
        rejected = [e.strategy_id for e in evals if e.strategy_id not in supporting]
        total = selected.private_passed + selected.private_failed
        confidence = (selected.private_passed / total) if total else None

        return FinalResult(
            final_answer=selected.code,
            selected_candidate_id=selected.strategy_id,
            confidence=confidence,
            deterministic_evidence={
                "private_passed": selected.private_passed,
                "private_failed": selected.private_failed,
            },
            supporting_candidates=supporting,
            rejected_candidates=rejected,
            unresolved_issues=[] if selected.private_failed == 0 else ["selected candidate has failing private tests"],
            known_risks=[],
            budget_summary=budget_snapshot,
            lineage_summary=lineage_summary,
        )
