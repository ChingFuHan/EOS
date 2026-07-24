"""EOS-006: Draft -> Resolve -> Sealed Manifest, including all HardStop paths."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from eos.core import HardStop, ResolveError, resolve_experiment
from eos.providers.errors import ProviderUnavailableError
from eos.providers.opencode import HttpResponse, OpenCodeAdapter
from eos.sandbox import load_default_budget_profiles
from eos.schemas import ExperimentDraft, ResolvedExperimentManifest

NOW = "2026-07-24T00:00:00Z"
FREE_ENTRY = {
    "id": "big-pickle", "version": "bp-1", "fingerprint": "fp-1",
    "pricing": {"free": True}, "capabilities": {"seed": True, "token_usage": True},
}


def make_transport(models, models_status=200, raise_=False):
    def transport(method, url, headers, body):
        if raise_:
            raise ProviderUnavailableError("net down")
        if url.endswith("/models"):
            return HttpResponse(status_code=models_status, json_body={"data": models})
        return HttpResponse(status_code=404)
    return transport


def adapter_with(entry, available=True):
    status = 200 if available else 503
    return OpenCodeAdapter(api_key="k", transport=make_transport([entry], models_status=status))


def draft(**overrides):
    base = dict(
        experiment_name="exp", desired_provider="opencode", desired_model_id="big-pickle",
        task_set_ref="ts", budget_profile_ref="medium_v1",
    )
    base.update(overrides)
    return ExperimentDraft(**base)


def _resolve(adapter, d=None, budget_ref=None):
    d = d or draft(**({"budget_profile_ref": budget_ref} if budget_ref else {}))
    return resolve_experiment(
        d, adapter, load_default_budget_profiles(),
        sandbox_backend="wsl2-ubuntu", runtime_hash="rt", task_set_hash="tsh", now=NOW,
    )


def test_resolve_success_seals_free_only_manifest():
    manifest = _resolve(adapter_with(FREE_ENTRY))
    assert isinstance(manifest, ResolvedExperimentManifest)
    assert manifest.free_only_verified is True
    assert manifest.model_id == "big-pickle"
    assert manifest.model_version == "bp-1"
    assert manifest.sealed_at == NOW
    assert manifest.budget_profile.profile_id == "medium_v1"


def test_sealed_manifest_is_immutable():
    manifest = _resolve(adapter_with(FREE_ENTRY))
    with pytest.raises((ValidationError, AttributeError, TypeError)):
        manifest.provider = "someone-else"


def test_provider_unavailable_hard_stops():
    with pytest.raises(HardStop):
        _resolve(adapter_with(FREE_ENTRY, available=False))


def test_transport_error_hard_stops():
    adapter = OpenCodeAdapter(api_key="k", transport=make_transport([FREE_ENTRY], raise_=True))
    with pytest.raises(HardStop):
        _resolve(adapter)


def test_non_free_hard_stops():
    paid = {**FREE_ENTRY, "pricing": {"prompt": "0.01", "completion": "0.0"}}
    with pytest.raises(HardStop):
        _resolve(adapter_with(paid))


def test_undeterminable_pricing_hard_stops():
    no_price = {"id": "big-pickle", "version": "bp-1", "fingerprint": "fp-1"}
    with pytest.raises(HardStop):
        _resolve(adapter_with(no_price))


def test_model_mismatch_hard_stops_no_silent_switch():
    with pytest.raises(HardStop):
        _resolve(adapter_with(FREE_ENTRY), d=draft(desired_model_id="other-model"))


def test_unknown_budget_ref_is_resolve_error():
    with pytest.raises(ResolveError):
        _resolve(adapter_with(FREE_ENTRY), budget_ref="does_not_exist")


def test_missing_metadata_recorded_unavailable():
    entry = {"id": "big-pickle", "pricing": {"free": True}}
    manifest = _resolve(adapter_with(entry))
    assert "model_version" in manifest.unavailable_capabilities
    assert "model_fingerprint" in manifest.unavailable_capabilities
    assert manifest.model_version is None
