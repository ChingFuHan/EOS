"""content_hash is deterministic, content-sensitive, and stable across equal instances."""

from __future__ import annotations

from eos.schemas import CORE_MODELS, PromptSpec, StrategyGenome, compute_content_hash


def test_compute_content_hash_is_deterministic():
    a = compute_content_hash({"b": 1, "a": 2})
    b = compute_content_hash({"a": 2, "b": 1})  # key order must not matter
    assert a == b
    assert len(a) == 64  # sha256 hex


def test_equal_models_hash_equal():
    p1 = PromptSpec(prompt_id="p", version="1", template="x", variables={"a": "1"})
    p2 = PromptSpec(prompt_id="p", version="1", template="x", variables={"a": "1"})
    assert p1.content_hash() == p2.content_hash()


def test_content_change_changes_hash():
    p1 = PromptSpec(prompt_id="p", version="1", template="x")
    p2 = PromptSpec(prompt_id="p", version="1", template="y")
    assert p1.content_hash() != p2.content_hash()


def test_genome_lineage_hash_ignores_identity():
    g1 = StrategyGenome(genome_id="g1", role_set=["worker"])
    g2 = StrategyGenome(genome_id="DIFFERENT", parent_genome_ids=["x"], role_set=["worker"])
    assert g1.lineage_hash() == g2.lineage_hash()
    assert g1.content_hash() != g2.content_hash()


def test_all_core_samples_hash_stably(samples):
    for model in CORE_MODELS:
        instance = samples[model]
        assert instance.content_hash() == instance.content_hash()
        assert len(instance.content_hash()) == 64
