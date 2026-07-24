"""Availability / capability / free-only probes (v2 §6.2, §8, §11.2).

Free-only policy is default-deny: a provider is treated as free ONLY on positive evidence of
zero cost. Undeterminable pricing => not verified => the resolver Hard Stops (REQ-SEC-011).
"""

from __future__ import annotations

from typing import Any

from eos.schemas.experiment import ModelCapability

from .base import AvailabilityResult, ModelAdapter


def run_availability_probe(adapter: ModelAdapter) -> AvailabilityResult:
    return adapter.healthcheck()


def run_capability_probe(adapter: ModelAdapter) -> ModelCapability:
    return adapter.probe()


def interpret_pricing(pricing: dict[str, Any] | None) -> bool | None:
    """Return True if verifiably free, False if verifiably paid, None if undeterminable."""
    if not pricing:
        return None
    if pricing.get("free") is True:
        return True
    if pricing.get("free") is False:
        return False
    cost_keys = [k for k in ("prompt", "completion", "input", "output") if k in pricing]
    if cost_keys:
        try:
            return all(float(pricing[k]) == 0.0 for k in cost_keys)
        except (TypeError, ValueError):
            return None
    return None


def check_free_only(pricing: dict[str, Any] | None, free_only_required: bool) -> tuple[bool, str]:
    """Return (verified, reason). ``verified`` is True only when the policy is satisfied."""
    if not free_only_required:
        return True, "free_only not required"
    free = interpret_pricing(pricing)
    if free is True:
        return True, "pricing shows zero cost"
    if free is False:
        return False, "pricing shows non-zero cost (paid)"
    return False, "pricing undeterminable; free-only cannot be verified (default deny)"
