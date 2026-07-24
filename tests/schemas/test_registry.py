"""CORE_MODELS registry covers exactly the v2 §14 model list; each is a distinct EosModel."""

from __future__ import annotations

from eos.schemas import CORE_MODELS, EosModel


def test_core_models_count_matches_plan():
    # v2 §14 enumerates 28 core models.
    assert len(CORE_MODELS) == 28


def test_core_models_are_unique():
    assert len(set(CORE_MODELS)) == len(CORE_MODELS)


def test_all_core_models_are_eos_models():
    for model in CORE_MODELS:
        assert issubclass(model, EosModel), model
        assert isinstance(model.SCHEMA_VERSION, str)


def test_all_core_models_have_a_sample(samples):
    # Every core model has a constructible valid instance (acceptance: models validate).
    for model in CORE_MODELS:
        assert model in samples, f"missing sample for {model.__name__}"
        assert isinstance(samples[model], model)
