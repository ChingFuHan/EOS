"""EOS core: errors, resolver (EOS-006), and later the orchestrator/state machine/budget guard."""

from __future__ import annotations

from .budget_guard import BudgetGuard
from .errors import EosError, HardStop, ResolveError
from .orchestrator import Orchestrator
from .resolver import resolve_experiment
from .state_machine import InvalidTransitionError, State, StateMachine

__all__ = [
    "EosError",
    "HardStop",
    "ResolveError",
    "resolve_experiment",
    "BudgetGuard",
    "Orchestrator",
    "State",
    "StateMachine",
    "InvalidTransitionError",
]
