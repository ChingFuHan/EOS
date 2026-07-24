"""Budget guard (EOS-012; v2 §7, §17.1).

Tracks token/request/retry/round/wall-clock usage against a BudgetProfile. Exceeding ANY hard
limit raises HardStop (REQ-BUDGET-004). Retries count toward requests, tokens, and time
(REQ-BUDGET-005 — the caller includes retry usage in `charge`).
"""

from __future__ import annotations

from eos.schemas.experiment import BudgetProfile

from .errors import HardStop


class BudgetGuard:
    def __init__(self, profile: BudgetProfile) -> None:
        self.profile = profile
        self.total_tokens = 0
        self.requests = 0
        self.retries = 0
        self.rounds = 0
        self.wall_clock_seconds = 0.0

    def start_round(self) -> None:
        self.rounds += 1
        if self.rounds > self.profile.max_rounds:
            raise HardStop(f"budget exceeded: rounds {self.rounds} > {self.profile.max_rounds}")

    def charge(
        self,
        input_tokens: int = 0,
        output_tokens: int = 0,
        requests: int = 1,
        retries: int = 0,
        wall_clock_seconds: float = 0.0,
    ) -> None:
        self.total_tokens += input_tokens + output_tokens
        self.requests += requests
        self.retries += retries
        self.wall_clock_seconds += wall_clock_seconds
        self._check()

    def _check(self) -> None:
        p = self.profile
        if self.total_tokens > p.max_total_tokens:
            raise HardStop(f"budget exceeded: tokens {self.total_tokens} > {p.max_total_tokens}")
        if self.requests > p.max_requests:
            raise HardStop(f"budget exceeded: requests {self.requests} > {p.max_requests}")
        if self.retries > p.max_retries:
            raise HardStop(f"budget exceeded: retries {self.retries} > {p.max_retries}")
        if self.wall_clock_seconds > p.max_wall_clock_seconds:
            raise HardStop(
                f"budget exceeded: wall_clock {self.wall_clock_seconds} > {p.max_wall_clock_seconds}"
            )

    def snapshot(self) -> dict[str, float]:
        return {
            "total_tokens": self.total_tokens,
            "requests": self.requests,
            "retries": self.retries,
            "rounds": self.rounds,
            "wall_clock_seconds": self.wall_clock_seconds,
        }

    @classmethod
    def from_snapshot(cls, profile: BudgetProfile, snapshot: dict) -> "BudgetGuard":
        guard = cls(profile)
        guard.total_tokens = int(snapshot.get("total_tokens", 0))
        guard.requests = int(snapshot.get("requests", 0))
        guard.retries = int(snapshot.get("retries", 0))
        guard.rounds = int(snapshot.get("rounds", 0))
        guard.wall_clock_seconds = float(snapshot.get("wall_clock_seconds", 0.0))
        return guard
