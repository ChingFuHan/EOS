"""Every core model serializes to JSON and validates back to an equal instance."""

from __future__ import annotations

import pytest

from eos.schemas import CORE_MODELS


@pytest.mark.parametrize("model", CORE_MODELS, ids=[m.__name__ for m in CORE_MODELS])
def test_json_round_trip(model, samples):
    original = samples[model]
    dumped = original.model_dump_json()
    restored = model.model_validate_json(dumped)
    assert restored == original


@pytest.mark.parametrize("model", CORE_MODELS, ids=[m.__name__ for m in CORE_MODELS])
def test_dict_round_trip(model, samples):
    original = samples[model]
    restored = model.model_validate(original.model_dump())
    assert restored == original


def test_extra_fields_are_rejected(samples):
    from eos.schemas import BudgetProfile

    data = samples[BudgetProfile].model_dump()
    data["unexpected"] = 1
    with pytest.raises(Exception):
        BudgetProfile.model_validate(data)
