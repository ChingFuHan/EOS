"""Policy Engine (EOS-011; v2 §11.10, §12.2).

The ONLY module that may approve and apply a Strategy Mutation (REQ-SEC-007, REQ-EVO-010).
It defaults to deny and approves a proposal only when ALL hold:
- the target field is on the genome's agent-mutable allowlist (not a protected/system field),
- the mutation type maps to that exact field (v2 §9.5),
- the proposal's parent id matches the parent genome.
Approved proposals are applied via ``apply_mutation`` and produce a `LineageRecord`.
"""

from __future__ import annotations

from eos.evolution.mutation import apply_mutation
from eos.schemas.common import MUTATION_FIELD_MAP, compute_content_hash
from eos.schemas.evolution import LineageRecord, MutationProposal, PolicyDecision
from eos.schemas.strategy import StrategyGenome


class PolicyEngine:
    def _decision_id(self, proposal: MutationProposal) -> str:
        return "pd-" + compute_content_hash(
            {"proposal": proposal.proposal_id, "field": proposal.field_path}
        )[:12]

    def validate(self, proposal: MutationProposal, parent: StrategyGenome) -> PolicyDecision:
        did = self._decision_id(proposal)
        head = proposal.field_path.split(".", 1)[0]

        if head not in StrategyGenome.AGENT_MUTABLE_FIELDS:
            return PolicyDecision(
                decision_id=did, proposal_id=proposal.proposal_id, approved=False,
                reason=f"field '{head}' is protected / not agent-mutable",
                validated_against=["REQ-EVO-009", "REQ-SEC-007"],
            )
        if MUTATION_FIELD_MAP.get(proposal.mutation_type) != head:
            return PolicyDecision(
                decision_id=did, proposal_id=proposal.proposal_id, approved=False,
                reason=f"mutation_type {proposal.mutation_type.value} may not target '{head}'",
                validated_against=["REQ-EVO-009"],
            )
        if proposal.parent_genome_id != parent.genome_id:
            return PolicyDecision(
                decision_id=did, proposal_id=proposal.proposal_id, approved=False,
                reason="parent genome id mismatch",
                validated_against=["REQ-EVO-009"],
            )
        return PolicyDecision(
            decision_id=did, proposal_id=proposal.proposal_id, approved=True,
            reason="allowlisted mutation on agent-mutable field",
            validated_against=["REQ-EVO-009", "REQ-EVO-010"],
        )

    def apply(
        self, proposal: MutationProposal, parent: StrategyGenome, round_index: int = 0
    ) -> tuple[PolicyDecision, StrategyGenome | None, LineageRecord | None]:
        decision = self.validate(proposal, parent)
        if not decision.approved:
            return decision, None, None
        child = apply_mutation(parent, proposal)
        lineage = LineageRecord(
            lineage_id="lin-" + child.genome_id,
            child_genome_id=child.genome_id,
            parent_genome_ids=[parent.genome_id],
            mutation_proposal_id=proposal.proposal_id,
            policy_decision_id=decision.decision_id,
            round_index=round_index,
        )
        return decision, child, lineage
