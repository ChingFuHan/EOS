"""Experiment resolver: Draft -> Resolve -> Sealed Manifest (v2 §6, §11.2).

Order of checks (any failure that the Plan classifies as terminal raises HardStop):
1. Availability probe            -> unavailable => HardStop (D-017)
2. No silent model/provider swap -> mismatch => HardStop (v2 §6.4)
3. Capability probe              -> unknowns recorded as unavailable (v2 §8)
4. Free-only policy              -> not verified => HardStop (REQ-SEC-011, default deny)
5. Budget profile resolution     -> unknown ref => ResolveError
6. Build immutable sealed manifest (REQ-DATA-004)

The manifest is a frozen model, so "sealing" is simply its construction — it cannot be mutated.
"""

from __future__ import annotations

from eos.providers.base import ModelAdapter
from eos.providers.probe import check_free_only, run_availability_probe, run_capability_probe
from eos.schemas.common import compute_content_hash
from eos.schemas.experiment import (
    BudgetProfile,
    ExperimentDraft,
    ResolvedExperimentManifest,
)

from .errors import HardStop, ResolveError


def _adapter_pricing(adapter: ModelAdapter):
    getter = getattr(adapter, "pricing_snapshot", None)
    return getter() if callable(getter) else None


def resolve_experiment(
    draft: ExperimentDraft,
    adapter: ModelAdapter,
    budget_profiles: dict[str, BudgetProfile],
    *,
    sandbox_backend: str,
    runtime_hash: str,
    task_set_hash: str,
    now: str,
    baselines: list[str] | None = None,
) -> ResolvedExperimentManifest:
    # 1. availability
    availability = run_availability_probe(adapter)
    if not availability.available:
        raise HardStop(f"provider unavailable: {availability.error or 'unknown'}")

    # 2. no silent model/provider switch (v2 §6.4)
    adapter_model = getattr(adapter, "model_id", None)
    adapter_provider = getattr(adapter, "provider", None)
    if adapter_model != draft.desired_model_id:
        raise HardStop(
            f"model mismatch: adapter {adapter_model!r} != draft {draft.desired_model_id!r} "
            "(no silent model switch)"
        )
    if adapter_provider != draft.desired_provider:
        raise HardStop(
            f"provider mismatch: adapter {adapter_provider!r} != draft {draft.desired_provider!r}"
        )

    # 3. capability probe; unknowns become unavailable_capabilities
    capability = run_capability_probe(adapter)
    unavailable = list(capability.unavailable_fields())
    model_version = getattr(adapter, "resolved_model_version", None)
    model_fingerprint = getattr(adapter, "resolved_model_fingerprint", None)
    if model_version is None:
        unavailable.append("model_version")
    if model_fingerprint is None:
        unavailable.append("model_fingerprint")
    unavailable = sorted(set(unavailable))

    # 4. free-only policy (default deny)
    pricing = _adapter_pricing(adapter)
    verified, reason = check_free_only(pricing, draft.free_only)
    if draft.free_only and not verified:
        raise HardStop(f"free-only policy failed: {reason}")

    # 5. budget profile
    try:
        budget = budget_profiles[draft.budget_profile_ref]
    except KeyError:
        raise ResolveError(f"unknown budget profile {draft.budget_profile_ref!r}") from None

    # 6. deterministic experiment id + sealed manifest
    experiment_id = "exp-" + compute_content_hash(
        {
            "name": draft.experiment_name,
            "provider": draft.desired_provider,
            "model_id": draft.desired_model_id,
            "task_set_hash": task_set_hash,
            "runtime_hash": runtime_hash,
            "budget_profile_ref": draft.budget_profile_ref,
            "fingerprint": model_fingerprint,
        }
    )[:16]

    return ResolvedExperimentManifest(
        experiment_id=experiment_id,
        provider=draft.desired_provider,
        model_id=draft.desired_model_id,
        model_version=model_version,
        model_fingerprint=model_fingerprint,
        capability_snapshot=capability,
        unavailable_capabilities=unavailable,
        availability_snapshot_at=now,
        pricing_snapshot=pricing,
        free_only_verified=True,  # only reachable when verified (or free_only not required)
        task_set_hash=task_set_hash,
        runtime_hash=runtime_hash,
        sandbox_backend=sandbox_backend,
        budget_profile=budget,
        baselines=baselines or [],
        repetition_count=draft.repetition_count,
        created_at=now,
        sealed_at=now,
    )
