"""Evolution core (EOS-011): diversity, selection, mutation, next population."""

from __future__ import annotations

from .diversity import diversity_distance, diversity_features
from .mutation import MutationApplicationError, apply_mutation
from .population import build_next_population
from .selection import CandidateEvaluation, SelectionResult, select

__all__ = [
    "diversity_features",
    "diversity_distance",
    "apply_mutation",
    "MutationApplicationError",
    "build_next_population",
    "CandidateEvaluation",
    "SelectionResult",
    "select",
]
