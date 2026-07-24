"""EOS-011: Policy Engine default-deny, allowlist enforcement, apply + lineage integrity."""

from __future__ import annotations

from eos.policies import PolicyEngine
from eos.schemas import MutationProposal, MutationType, StrategyGenome

PARENT = StrategyGenome(genome_id="g1", role_set=["worker"], prompt_versions={"worker": "1"})


def _legal_proposal():
    return MutationProposal(
        proposal_id="m1", parent_genome_id="g1",
        mutation_type=MutationType.PROMPT_VARIABLE, field_path="prompt_versions.worker",
        proposed_value="2",
    )


def test_legal_mutation_is_approved_and_applied():
    decision, child, lineage = PolicyEngine().apply(_legal_proposal(), PARENT, round_index=1)
    assert decision.approved is True
    assert child is not None
    assert child.prompt_versions["worker"] == "2"     # target field mutated
    assert child.role_set == ["worker"]               # other fields unchanged
    assert child.parent_genome_ids == ["g1"]          # lineage recorded
    assert child.genome_id != "g1"                    # fresh identity


def test_lineage_record_integrity():
    decision, child, lineage = PolicyEngine().apply(_legal_proposal(), PARENT, round_index=2)
    assert lineage.child_genome_id == child.genome_id
    assert lineage.parent_genome_ids == ["g1"]
    assert lineage.mutation_proposal_id == "m1"
    assert lineage.policy_decision_id == decision.decision_id
    assert lineage.round_index == 2


def test_protected_field_is_denied_default_deny():
    # Bypass schema validation to craft an illegal proposal; the engine must still deny it.
    illegal = MutationProposal.model_construct(
        proposal_id="x", parent_genome_id="g1",
        mutation_type=MutationType.PROMPT_VARIABLE, field_path="genome_id", proposed_value="hacked",
    )
    decision, child, lineage = PolicyEngine().apply(illegal, PARENT)
    assert decision.approved is False
    assert child is None and lineage is None


def test_type_field_mismatch_is_denied():
    mismatched = MutationProposal.model_construct(
        proposal_id="x", parent_genome_id="g1",
        mutation_type=MutationType.PROMPT_VARIABLE, field_path="model_assignments.worker",
        proposed_value="v",
    )
    assert PolicyEngine().validate(mismatched, PARENT).approved is False


def test_parent_mismatch_is_denied():
    other_parent = StrategyGenome(genome_id="different")
    assert PolicyEngine().validate(_legal_proposal(), other_parent).approved is False


def test_denied_proposal_produces_no_child():
    illegal = MutationProposal.model_construct(
        proposal_id="x", parent_genome_id="g1",
        mutation_type=MutationType.MODEL_ASSIGNMENT, field_path="workflow_steps",
        proposed_value="v",
    )
    decision, child, lineage = PolicyEngine().apply(illegal, PARENT)
    assert not decision.approved and child is None
