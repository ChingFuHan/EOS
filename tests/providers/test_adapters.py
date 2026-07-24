"""EOS-005: adapter contract, replay determinism, live-mode-no-cache, formal-benchmark guard."""

from __future__ import annotations

import pytest

from eos.providers import (
    AdapterConfig,
    FakeAdapter,
    Message,
    ModelAdapter,
    ModelRequest,
    ModelResponse,
    ReplayAdapter,
    ReplayMissError,
    StubAdapter,
    assert_formal_benchmark_capable,
)
from eos.providers.errors import AdapterTimeoutError
from eos.schemas.common import AdapterMode


def _req(text: str = "add(2,3)") -> ModelRequest:
    return ModelRequest(model_id="big-pickle", messages=[Message(role="user", content=text)])


# --- contract ---------------------------------------------------------------

@pytest.mark.parametrize("adapter", [FakeAdapter(), StubAdapter(available=True), ReplayAdapter({})])
def test_adapters_implement_contract(adapter):
    assert isinstance(adapter, ModelAdapter)
    assert callable(adapter.generate)
    cap = adapter.probe()
    health = adapter.healthcheck()
    assert hasattr(cap, "supports_seed")
    assert isinstance(health.available, bool)


def test_fake_generate_is_deterministic_and_counts_tokens():
    fake = FakeAdapter()
    r1 = fake.generate(_req())
    r2 = fake.generate(_req())
    assert r1 == r2
    assert r1.adapter_mode == AdapterMode.FAKE
    assert r1.input_tokens is not None and r1.output_tokens is not None
    assert r1.text.startswith("FAKE::")


# --- stub error paths -------------------------------------------------------

def test_stub_raises_on_generate():
    stub = StubAdapter()
    with pytest.raises(AdapterTimeoutError):
        stub.generate(_req())


def test_stub_reports_unavailable_by_default():
    assert StubAdapter().healthcheck().available is False
    assert StubAdapter(available=True).healthcheck().available is True


# --- replay determinism -----------------------------------------------------

def test_replay_is_deterministic():
    req = _req()
    recorded = ModelResponse(text="def add(a,b): return a+b", model_id="big-pickle",
                             adapter_mode=AdapterMode.REPLAY, input_tokens=5, output_tokens=7)
    replay = ReplayAdapter.from_pairs([(req, recorded)])
    assert replay.generate(_req()) == recorded          # same request hash -> same response
    assert replay.generate(_req()) == replay.generate(_req())


def test_replay_miss_never_falls_back_to_live():
    replay = ReplayAdapter({})
    with pytest.raises(ReplayMissError):
        replay.generate(_req("unseen"))


# --- live mode no implicit cache (REQ-DATA-008) -----------------------------

def test_live_config_forbids_response_cache():
    with pytest.raises(Exception):
        AdapterConfig(adapter_mode=AdapterMode.LIVE, allow_response_cache=True)
    cfg = AdapterConfig(adapter_mode=AdapterMode.LIVE)
    assert cfg.allow_response_cache is False


# --- formal-benchmark guard (REQ-DATA-009) ----------------------------------

def test_test_adapters_are_not_formal_benchmark_capable():
    for adapter in (FakeAdapter(), StubAdapter(), ReplayAdapter({})):
        assert adapter.FORMAL_BENCHMARK_CAPABLE is False
        with pytest.raises(ValueError):
            assert_formal_benchmark_capable(adapter)


def test_request_hash_ignores_request_id():
    a = ModelRequest(model_id="m", messages=[Message(role="user", content="x")], request_id="r1")
    b = ModelRequest(model_id="m", messages=[Message(role="user", content="x")], request_id="r2")
    assert a.request_hash() == b.request_hash()
