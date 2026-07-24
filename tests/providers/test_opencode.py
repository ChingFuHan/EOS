"""EOS-006: OpenCode adapter via injected transport (no network, no credentials)."""

from __future__ import annotations

import pytest

from eos.providers import Message, ModelRequest
from eos.providers.errors import ProviderUnavailableError
from eos.providers.opencode import HttpResponse, OpenCodeAdapter

BP = {
    "id": "big-pickle",
    "version": "bp-1",
    "fingerprint": "fp-1",
    "pricing": {"free": True},
    "capabilities": {"seed": True, "token_usage": True, "structured_output": False},
}


def make_transport(models=None, chat=None, models_status=200, chat_status=200, raise_=False):
    def transport(method, url, headers, body):
        if raise_:
            raise ProviderUnavailableError("net down")
        if url.endswith("/models"):
            return HttpResponse(status_code=models_status, json_body={"data": models or []})
        if url.endswith("/chat/completions"):
            return HttpResponse(status_code=chat_status, json_body=chat)
        return HttpResponse(status_code=404)
    return transport


def test_no_credentials_is_unavailable():
    adapter = OpenCodeAdapter(api_key="", transport=make_transport([BP]))
    assert adapter.has_credentials() is False
    assert adapter.healthcheck().available is False


def test_healthcheck_available_with_models_200():
    adapter = OpenCodeAdapter(api_key="k", transport=make_transport([BP]))
    assert adapter.healthcheck().available is True


def test_healthcheck_transport_error_is_unavailable():
    adapter = OpenCodeAdapter(api_key="k", transport=make_transport(raise_=True))
    result = adapter.healthcheck()
    assert result.available is False and result.error


def test_healthcheck_non_200_unavailable():
    adapter = OpenCodeAdapter(api_key="k", transport=make_transport([BP], models_status=503))
    assert adapter.healthcheck().available is False


def test_probe_reads_capabilities_and_records_unknown_as_none():
    adapter = OpenCodeAdapter(api_key="k", transport=make_transport([BP]))
    cap = adapter.probe()
    assert cap.supports_seed is True
    assert cap.reports_token_usage is True
    assert cap.supports_structured_output is False
    assert cap.supports_tool_calling is None  # missing -> unavailable, not assumed
    assert adapter.resolved_model_version == "bp-1"
    assert adapter.resolved_model_fingerprint == "fp-1"


def test_probe_missing_metadata_is_unavailable():
    entry = {"id": "big-pickle"}
    adapter = OpenCodeAdapter(api_key="k", transport=make_transport([entry]))
    cap = adapter.probe()
    assert set(cap.unavailable_fields()) >= {
        "supports_seed", "supports_structured_output", "supports_tool_calling", "reports_token_usage"
    }
    assert adapter.resolved_model_version is None
    assert adapter.resolved_model_fingerprint is None


def test_generate_parses_text_and_usage():
    chat = {
        "choices": [{"message": {"content": "def add(a,b): return a+b"}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5},
    }
    adapter = OpenCodeAdapter(api_key="k", transport=make_transport([BP], chat=chat))
    resp = adapter.generate(ModelRequest(model_id="big-pickle", messages=[Message(role="user", content="add")]))
    assert resp.text.startswith("def add")
    assert resp.input_tokens == 10 and resp.output_tokens == 5
    assert resp.finish_reason == "stop"


def test_generate_without_credentials_raises():
    adapter = OpenCodeAdapter(api_key="", transport=make_transport([BP]))
    with pytest.raises(ProviderUnavailableError):
        adapter.generate(ModelRequest(model_id="big-pickle", messages=[Message(role="user", content="x")]))


def test_pricing_snapshot():
    adapter = OpenCodeAdapter(api_key="k", transport=make_transport([BP]))
    assert adapter.pricing_snapshot() == {"free": True}
