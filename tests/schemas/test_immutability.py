"""Frozen (immutable) models reject mutation; agent-mutable genome allows allowlisted edits."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from eos.schemas import CORE_MODELS, EosModel, FrozenModel, StrategyGenome


FROZEN_MODELS = [m for m in CORE_MODELS if issubclass(m, FrozenModel)]
MUTABLE_MODELS = [m for m in CORE_MODELS if not issubclass(m, FrozenModel)]


@pytest.mark.parametrize("model", FROZEN_MODELS, ids=[m.__name__ for m in FROZEN_MODELS])
def test_frozen_models_reject_assignment(model, samples):
    instance = samples[model]
    field = next(iter(model.model_fields))
    with pytest.raises((ValidationError, AttributeError, TypeError)):
        setattr(instance, field, getattr(instance, field))


def test_sealed_manifest_is_frozen(samples):
    from eos.schemas import ResolvedExperimentManifest

    manifest = samples[ResolvedExperimentManifest]
    with pytest.raises((ValidationError, AttributeError, TypeError)):
        manifest.provider = "other"  # REQ-DATA-004: sealed manifest is immutable


def test_genome_is_agent_mutable():
    genome = StrategyGenome(genome_id="g1")
    # Assignment to an allowlisted field is permitted (validate_assignment keeps it valid).
    genome.prompt_versions = {"worker": "2"}
    assert genome.prompt_versions == {"worker": "2"}


def test_genome_allowlist_excludes_identity_fields():
    assert "genome_id" not in StrategyGenome.AGENT_MUTABLE_FIELDS
    assert "parent_genome_ids" not in StrategyGenome.AGENT_MUTABLE_FIELDS
    # The allowlist matches the mutation field map values.
    from eos.schemas import MUTATION_FIELD_MAP

    assert set(MUTATION_FIELD_MAP.values()) <= StrategyGenome.AGENT_MUTABLE_FIELDS
