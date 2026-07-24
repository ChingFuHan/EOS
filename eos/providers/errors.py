"""Adapter error taxonomy (v2 §16 error classification).

These map onto orchestrator handling later: ``ProviderUnavailableError`` / ``ProviderNotFreeError``
-> HARD_STOP; ``RateLimitError`` / ``AdapterTimeoutError`` -> limited retry; ``ReplayMissError``
-> deterministic test failure.
"""

from __future__ import annotations


class AdapterError(Exception):
    """Base class for all model-adapter errors."""


class ProviderUnavailableError(AdapterError):
    """Provider/model is unavailable — triggers HARD_STOP (D-017, REQ-SEC-011)."""


class ProviderNotFreeError(AdapterError):
    """Provider is not free under the free-only policy — triggers HARD_STOP (REQ-SEC-011)."""


class RateLimitError(AdapterError):
    """Transient rate-limit — eligible for limited retry."""


class AdapterTimeoutError(AdapterError):
    """Request timed out — eligible for limited retry."""


class ReplayMissError(AdapterError):
    """A replay cassette had no recorded response for the request hash (never falls back to live)."""
