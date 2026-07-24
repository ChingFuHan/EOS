"""Shared base classes, enums, constants, and hash/version helpers for EOS schemas.

Design (v2 §14):
- Every model declares field types + necessity via Pydantic.
- Immutable models (sealed manifests, results, trace) subclass ``FrozenModel``.
- Agent-mutable models (only ``StrategyGenome``) subclass ``EosModel`` and expose an
  explicit ``AGENT_MUTABLE_FIELDS`` allowlist; nothing else is mutable by agents.
- Hash/version: ``content_hash()`` is a stable SHA-256 over canonical JSON;
  ``SCHEMA_VERSION`` is a per-model class version.

This module implements only passive data contracts. Behaviour (mutation application,
policy gating, sandbox execution) lives in later cards.
"""

from __future__ import annotations

import hashlib
import json
from enum import Enum
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict


def canonical_json(data: Any) -> str:
    """Deterministic JSON encoding used for hashing (sorted keys, compact, UTF-8)."""
    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )


def compute_content_hash(data: Any) -> str:
    """SHA-256 hex digest of the canonical JSON form of ``data``."""
    return hashlib.sha256(canonical_json(data).encode("utf-8")).hexdigest()


class EosModel(BaseModel):
    """Base for all EOS schemas. Rejects unknown fields; validates on assignment."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    SCHEMA_VERSION: ClassVar[str] = "1.0"

    def content_hash(self) -> str:
        """Stable hash of this model's JSON-serializable content."""
        return compute_content_hash(self.model_dump(mode="json"))


class FrozenModel(EosModel):
    """Immutable base: frozen instances (hashable, assignment raises)."""

    model_config = ConfigDict(extra="forbid", frozen=True)


# --- Enumerations -----------------------------------------------------------

class AdapterMode(str, Enum):
    """Model adapter execution modes (v2 §11.4)."""

    FAKE = "fake"
    STUB = "stub"
    REPLAY = "replay"
    LIVE = "live"


class FailureCategory(str, Enum):
    """Limited private-test failure categories (v2 §5.2). No test source is ever exposed."""

    WRONG_ANSWER = "wrong_answer"
    TIMEOUT = "timeout"
    EXCEPTION = "exception"
    TYPE_MISMATCH = "type_mismatch"
    BOUNDARY_CASE_FAILURE = "boundary_case_failure"
    RESOURCE_VIOLATION = "resource_violation"


class CandidateVisibility(str, Enum):
    """How much of the other candidates a consumer may see (v2 §13)."""

    NONE = "none"
    ANONYMIZED = "anonymized"
    SURVIVORS = "survivors"
    FINAL = "final"


class ConsumerRole(str, Enum):
    """Context-policy consumer roles (v2 §13). Only OFFLINE may see holdout data."""

    WORKER = "worker"
    JUDGE = "judge"
    FINAL = "final"
    OFFLINE = "offline"


class MutationType(str, Enum):
    """The MVP mutation allowlist (v2 §9.5). No other mutation type is legal."""

    PROMPT_VARIABLE = "prompt_variable"
    ROLE_TEMPLATE_SWAP = "role_template_swap"
    ROLE_ADD_REMOVE = "role_add_remove"
    CONTEXT_VISIBILITY = "context_visibility"
    TASK_DECOMPOSITION = "task_decomposition"
    REVISION_POLICY = "revision_policy"
    WORKFLOW_PARAMETER = "workflow_parameter"
    GENERATION_PARAMETER = "generation_parameter"
    MODEL_ASSIGNMENT = "model_assignment"


# Maps each legal mutation type to the single StrategyGenome field it may touch (v2 §9.5).
# Used by the Policy Engine (EOS-011); declared here so schemas and policy share one source.
MUTATION_FIELD_MAP: dict[MutationType, str] = {
    MutationType.PROMPT_VARIABLE: "prompt_versions",
    MutationType.ROLE_TEMPLATE_SWAP: "role_set",
    MutationType.ROLE_ADD_REMOVE: "role_set",
    MutationType.CONTEXT_VISIBILITY: "context_policy",
    MutationType.TASK_DECOMPOSITION: "task_decomposition",
    MutationType.REVISION_POLICY: "revision_policy",
    MutationType.WORKFLOW_PARAMETER: "workflow_steps",
    MutationType.GENERATION_PARAMETER: "generation_parameters",
    MutationType.MODEL_ASSIGNMENT: "model_assignments",
}

# Fixed MVP population shape (v2 §9.4).
FIXED_POPULATION_SIZE = 3
FIXED_ELITE_COUNT = 1
FIXED_DIVERSITY_SURVIVOR_COUNT = 1
FIXED_MUTATION_CHILD_COUNT = 1
