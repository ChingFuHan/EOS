"""Run state machine (EOS-012; v2 §16). Validates transitions and records the current state."""

from __future__ import annotations

from enum import Enum


class State(str, Enum):
    CREATE_DRAFT = "CREATE_DRAFT"
    RESOLVE_EXPERIMENT = "RESOLVE_EXPERIMENT"
    SEAL_MANIFEST = "SEAL_MANIFEST"
    INIT_RUN = "INIT_RUN"
    GENERATE_STRATEGIES = "GENERATE_STRATEGIES"
    EXECUTE_WORKERS = "EXECUTE_WORKERS"
    RUN_PUBLIC_TESTS = "RUN_PUBLIC_TESTS"
    RUN_PRIVATE_TESTS = "RUN_PRIVATE_TESTS"
    DETERMINISTIC_EVALUATE = "DETERMINISTIC_EVALUATE"
    BLIND_JUDGE = "BLIND_JUDGE"
    SELECT = "SELECT"
    PROPOSE_MUTATION = "PROPOSE_MUTATION"
    POLICY_VALIDATE = "POLICY_VALIDATE"
    BUILD_NEXT_POPULATION = "BUILD_NEXT_POPULATION"
    FINAL_SYNTHESIS = "FINAL_SYNTHESIS"
    RUN_COMPLETE = "RUN_COMPLETE"
    HARD_STOP = "HARD_STOP"


_TRANSITIONS: dict[State, set[State]] = {
    State.INIT_RUN: {State.GENERATE_STRATEGIES, State.HARD_STOP},
    State.GENERATE_STRATEGIES: {State.EXECUTE_WORKERS, State.HARD_STOP},
    State.EXECUTE_WORKERS: {State.RUN_PUBLIC_TESTS, State.HARD_STOP},
    State.RUN_PUBLIC_TESTS: {State.RUN_PRIVATE_TESTS, State.HARD_STOP},
    State.RUN_PRIVATE_TESTS: {State.DETERMINISTIC_EVALUATE, State.HARD_STOP},
    State.DETERMINISTIC_EVALUATE: {State.BLIND_JUDGE, State.SELECT, State.HARD_STOP},
    State.BLIND_JUDGE: {State.SELECT, State.HARD_STOP},
    State.SELECT: {State.PROPOSE_MUTATION, State.FINAL_SYNTHESIS, State.HARD_STOP},
    State.PROPOSE_MUTATION: {State.POLICY_VALIDATE, State.HARD_STOP},
    State.POLICY_VALIDATE: {State.BUILD_NEXT_POPULATION, State.HARD_STOP},
    State.BUILD_NEXT_POPULATION: {State.EXECUTE_WORKERS, State.FINAL_SYNTHESIS, State.HARD_STOP},
    State.FINAL_SYNTHESIS: {State.RUN_COMPLETE, State.HARD_STOP},
    State.RUN_COMPLETE: set(),
    State.HARD_STOP: set(),
}


class InvalidTransitionError(Exception):
    pass


class StateMachine:
    def __init__(self, initial: State = State.INIT_RUN) -> None:
        self.state = initial
        self.history: list[State] = [initial]

    def to(self, target: State) -> None:
        allowed = _TRANSITIONS.get(self.state, set())
        if target != State.HARD_STOP and target not in allowed:
            raise InvalidTransitionError(f"{self.state.value} -> {target.value} is not allowed")
        self.state = target
        self.history.append(target)
