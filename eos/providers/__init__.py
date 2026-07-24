"""Model adapter family (v2 §11.4). Fake/Stub/Replay here; Live OpenCode adapter in EOS-006."""

from __future__ import annotations

from .base import (
    AdapterConfig,
    AvailabilityResult,
    Message,
    ModelAdapter,
    ModelRequest,
    ModelResponse,
    assert_formal_benchmark_capable,
)
from .errors import (
    AdapterError,
    AdapterTimeoutError,
    ProviderNotFreeError,
    ProviderUnavailableError,
    RateLimitError,
    ReplayMissError,
)
from .fake import FakeAdapter
from .replay import ReplayAdapter
from .stub import StubAdapter

__all__ = [
    "AdapterConfig",
    "AvailabilityResult",
    "Message",
    "ModelAdapter",
    "ModelRequest",
    "ModelResponse",
    "assert_formal_benchmark_capable",
    "AdapterError",
    "AdapterTimeoutError",
    "ProviderNotFreeError",
    "ProviderUnavailableError",
    "RateLimitError",
    "ReplayMissError",
    "FakeAdapter",
    "StubAdapter",
    "ReplayAdapter",
]
