"""Replay adapter for deterministic regression tests (v2 §11.4, D-018).

Serves recorded responses keyed by ``ModelRequest.request_hash``. Never falls back to a live
call. NOT valid for formal benchmark conclusions (REQ-DATA-009): ``FORMAL_BENCHMARK_CAPABLE`` is
False, and ``assert_formal_benchmark_capable`` refuses it.
"""

from __future__ import annotations

from typing import ClassVar

from eos.schemas.common import AdapterMode
from eos.schemas.experiment import ModelCapability

from .base import (
    AdapterConfig,
    AvailabilityResult,
    ModelAdapter,
    ModelRequest,
    ModelResponse,
)
from .errors import ReplayMissError


class ReplayAdapter(ModelAdapter):
    """Deterministic replay from an in-memory cassette (request_hash -> ModelResponse)."""

    FORMAL_BENCHMARK_CAPABLE: ClassVar[bool] = False

    def __init__(
        self,
        cassette: dict[str, ModelResponse],
        capability: ModelCapability | None = None,
        config: AdapterConfig | None = None,
    ) -> None:
        super().__init__(config or AdapterConfig(adapter_mode=AdapterMode.REPLAY))
        self._cassette = dict(cassette)
        self._capability = capability or ModelCapability()

    @classmethod
    def from_pairs(cls, pairs: list[tuple[ModelRequest, ModelResponse]], **kwargs) -> "ReplayAdapter":
        """Build a cassette from (request, response) pairs, keyed by request hash."""
        cassette = {req.request_hash(): resp for req, resp in pairs}
        return cls(cassette, **kwargs)

    def generate(self, request: ModelRequest) -> ModelResponse:
        key = request.request_hash()
        try:
            return self._cassette[key]
        except KeyError:
            raise ReplayMissError(
                f"no recorded response for request hash {key} (replay never calls live)"
            ) from None

    def probe(self) -> ModelCapability:
        return self._capability

    def healthcheck(self) -> AvailabilityResult:
        return AvailabilityResult(available=True, provider="replay", model_id="replay",
                                  detail="replaying recorded cassette")
