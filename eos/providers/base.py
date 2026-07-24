"""Model adapter contract and request/response models (v2 §11.4).

Interface:
    generate(request) -> ModelResponse
    probe() -> ModelCapability
    healthcheck() -> AvailabilityResult

Modes (AdapterMode): fake / stub / replay / live. Only a Live adapter is formal-benchmark
capable (REQ-DATA-009); test adapters set ``FORMAL_BENCHMARK_CAPABLE = False``. A live adapter
must not enable an implicit response cache (REQ-DATA-008).
"""

from __future__ import annotations

import abc
from typing import Any, ClassVar, Literal

from pydantic import Field, model_validator

from eos.schemas.common import AdapterMode, FrozenModel, compute_content_hash
from eos.schemas.experiment import ModelCapability


class Message(FrozenModel):
    """A single OpenAI-compatible chat message."""

    role: Literal["system", "user", "assistant"]
    content: str


class ModelRequest(FrozenModel):
    """A model generation request. ``request_hash`` is stable and excludes volatile ids."""

    model_id: str
    messages: list[Message]
    generation_parameters: dict[str, Any] = Field(default_factory=dict)
    max_output_tokens: int | None = None
    request_id: str | None = None  # excluded from the hash

    def request_hash(self) -> str:
        payload = {
            "model_id": self.model_id,
            "messages": [m.model_dump(mode="json") for m in self.messages],
            "generation_parameters": self.generation_parameters,
            "max_output_tokens": self.max_output_tokens,
        }
        return compute_content_hash(payload)


class ModelResponse(FrozenModel):
    """A model generation response with usage accounting. Usage may be ``None`` (unavailable)."""

    text: str
    model_id: str
    adapter_mode: AdapterMode
    input_tokens: int | None = None
    output_tokens: int | None = None
    request_count: int = 1
    retry_count: int = 0
    latency_seconds: float = 0.0
    finish_reason: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class AvailabilityResult(FrozenModel):
    """Result of a healthcheck / availability probe (v2 §6.2)."""

    available: bool
    provider: str
    model_id: str
    checked_at: str | None = None
    detail: str | None = None
    error: str | None = None


class AdapterConfig(FrozenModel):
    """Per-adapter configuration. Live mode forbids an implicit response cache (REQ-DATA-008)."""

    adapter_mode: AdapterMode
    allow_response_cache: bool = False

    @model_validator(mode="after")
    def _live_no_cache(self) -> "AdapterConfig":
        if self.adapter_mode == AdapterMode.LIVE and self.allow_response_cache:
            raise ValueError("live adapter mode must not allow response cache (REQ-DATA-008)")
        return self


class ModelAdapter(abc.ABC):
    """Abstract model adapter. Concrete adapters: Fake, Stub, Replay (here); Live (EOS-006)."""

    #: Only a real Live adapter may produce formal benchmark conclusions (REQ-DATA-009).
    FORMAL_BENCHMARK_CAPABLE: ClassVar[bool] = False

    def __init__(self, config: AdapterConfig) -> None:
        self.config = config

    @property
    def mode(self) -> AdapterMode:
        return self.config.adapter_mode

    @abc.abstractmethod
    def generate(self, request: ModelRequest) -> ModelResponse: ...

    @abc.abstractmethod
    def probe(self) -> ModelCapability: ...

    @abc.abstractmethod
    def healthcheck(self) -> AvailabilityResult: ...


def assert_formal_benchmark_capable(adapter: ModelAdapter) -> None:
    """Guard used by benchmark code (Phase 7+): refuse non-live adapters (REQ-DATA-009)."""
    if not adapter.FORMAL_BENCHMARK_CAPABLE:
        raise ValueError(
            f"adapter mode {adapter.mode.value!r} is not valid for a formal benchmark; "
            "only a Live adapter may produce formal conclusions (REQ-DATA-009, D-018)"
        )
