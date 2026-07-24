"""Fake adapter for unit tests (v2 §11.4). Deterministic, offline, no real API."""

from __future__ import annotations

from typing import Callable

from eos.schemas.common import AdapterMode
from eos.schemas.experiment import ModelCapability

from .base import (
    AdapterConfig,
    AvailabilityResult,
    ModelAdapter,
    ModelRequest,
    ModelResponse,
)

Responder = Callable[[ModelRequest], str]


def _echo_last_user(request: ModelRequest) -> str:
    for message in reversed(request.messages):
        if message.role == "user":
            return f"FAKE::{message.content}"
    return "FAKE::"


class FakeAdapter(ModelAdapter):
    """Returns a deterministic response derived from the request (default: echo last user turn)."""

    def __init__(self, responder: Responder | None = None, config: AdapterConfig | None = None) -> None:
        super().__init__(config or AdapterConfig(adapter_mode=AdapterMode.FAKE))
        self._responder = responder or _echo_last_user

    def generate(self, request: ModelRequest) -> ModelResponse:
        text = self._responder(request)
        input_tokens = sum(len(m.content.split()) for m in request.messages)
        return ModelResponse(
            text=text,
            model_id=request.model_id,
            adapter_mode=self.mode,
            input_tokens=input_tokens,
            output_tokens=len(text.split()),
            request_count=1,
            retry_count=0,
            latency_seconds=0.0,
            finish_reason="stop",
        )

    def probe(self) -> ModelCapability:
        # A fake model is treated as fully capable for test purposes.
        return ModelCapability(
            supports_seed=True,
            supports_structured_output=True,
            supports_tool_calling=True,
            reports_token_usage=True,
            fingerprint_available=True,
        )

    def healthcheck(self) -> AvailabilityResult:
        return AvailabilityResult(available=True, provider="fake", model_id="fake", detail="fake adapter")
