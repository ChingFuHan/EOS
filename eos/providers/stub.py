"""Stub adapter for error-path testing (v2 §11.4).

Configurable to simulate provider failures so HARD_STOP / retry paths can be exercised
deterministically without a real API.
"""

from __future__ import annotations

from eos.schemas.common import AdapterMode
from eos.schemas.experiment import ModelCapability

from .base import (
    AdapterConfig,
    AvailabilityResult,
    ModelAdapter,
    ModelRequest,
    ModelResponse,
)
from .errors import AdapterTimeoutError


class StubAdapter(ModelAdapter):
    """Raises a configured error on generate and reports configurable availability."""

    def __init__(
        self,
        generate_error: Exception | None = None,
        available: bool = False,
        config: AdapterConfig | None = None,
    ) -> None:
        super().__init__(config or AdapterConfig(adapter_mode=AdapterMode.STUB))
        self._generate_error = generate_error if generate_error is not None else AdapterTimeoutError("stub timeout")
        self._available = available

    def generate(self, request: ModelRequest) -> ModelResponse:
        raise self._generate_error

    def probe(self) -> ModelCapability:
        # Unknowns are recorded as unavailable (None), never assumed (v2 §8).
        return ModelCapability()

    def healthcheck(self) -> AvailabilityResult:
        return AvailabilityResult(
            available=self._available,
            provider="stub",
            model_id="stub",
            error=None if self._available else "stub unavailable",
        )
