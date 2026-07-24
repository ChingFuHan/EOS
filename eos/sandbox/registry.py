"""Trusted runner registry and budget-profile loader (EOS-004; v2 §7.1, §12.1).

Security posture (REQ-SEC-001/002):
- No arbitrary shell string is ever accepted as a runner. A runner's ``command`` is a fixed
  argument list; the executable must be on a small allowlist and each argument must be a plain
  token (no whitespace, no shell metacharacters).
- A Task may only reference a ``runner_id`` present in the registry; unknown ids are rejected.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml
from pydantic import field_validator

from eos.schemas.common import FrozenModel
from eos.schemas.experiment import BudgetProfile
from eos.schemas.task import TestRunnerSpec

# A plain command-line token: letters, digits, and a few safe punctuation characters.
# Deliberately excludes whitespace and every shell metacharacter (; | & $ > < ` ( ) * ? etc).
_SAFE_ARG = re.compile(r"^[A-Za-z0-9._\-/=:+]+$")
_ALLOWED_EXECUTABLES = frozenset({"python", "python3", "pytest"})


class RegistryError(Exception):
    """Base class for runner-registry errors."""


class UnknownRunnerError(RegistryError):
    """Raised when a referenced runner_id is not in the registry."""


class InvalidRunnerError(RegistryError):
    """Raised when a registry entry is malformed."""


class RegisteredRunner(FrozenModel):
    """A trusted runner definition. The ``command`` is a fixed, validated argument list."""

    runner_id: str
    language: str
    runtime_version: str
    description: str | None = None
    command: list[str]
    default_timeout_seconds: int = 10
    resource_profile_id: str

    @field_validator("command")
    @classmethod
    def _command_is_safe(cls, v: list[str]) -> list[str]:
        if not v:
            raise ValueError("runner command must be a non-empty argument list")
        if v[0] not in _ALLOWED_EXECUTABLES:
            raise ValueError(
                f"runner executable {v[0]!r} is not on the allowlist {sorted(_ALLOWED_EXECUTABLES)}"
            )
        for arg in v:
            if not isinstance(arg, str) or not _SAFE_ARG.match(arg):
                raise ValueError(
                    f"unsafe runner argument {arg!r}: arbitrary shell strings are forbidden (REQ-SEC-001)"
                )
        return v

    @field_validator("default_timeout_seconds")
    @classmethod
    def _timeout_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("default_timeout_seconds must be positive")
        return v


class RunnerRegistry:
    """An immutable lookup of trusted runners."""

    def __init__(self, runners: dict[str, RegisteredRunner]) -> None:
        self._runners: dict[str, RegisteredRunner] = dict(runners)

    @classmethod
    def from_yaml(cls, path: str | Path) -> "RunnerRegistry":
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        raw = data.get("runners", {})
        if not isinstance(raw, dict):
            raise InvalidRunnerError("'runners' must be a mapping")
        runners: dict[str, RegisteredRunner] = {}
        for rid, entry in raw.items():
            try:
                runner = RegisteredRunner.model_validate(entry)
            except Exception as exc:  # normalize to registry error
                raise InvalidRunnerError(f"runner {rid!r}: {exc}") from exc
            if runner.runner_id != rid:
                raise InvalidRunnerError(
                    f"registry key {rid!r} does not match runner_id {runner.runner_id!r}"
                )
            runners[rid] = runner
        return cls(runners)

    def __contains__(self, runner_id: object) -> bool:
        return runner_id in self._runners

    def ids(self) -> tuple[str, ...]:
        return tuple(self._runners)

    def get(self, runner_id: str) -> RegisteredRunner:
        try:
            return self._runners[runner_id]
        except KeyError:
            raise UnknownRunnerError(runner_id) from None

    def validate_task_runner(self, spec: TestRunnerSpec) -> RegisteredRunner:
        """Return the trusted runner a Task references, or raise if it is unknown."""
        if spec.runner_id not in self._runners:
            raise UnknownRunnerError(spec.runner_id)
        return self._runners[spec.runner_id]


# --- Budget profiles --------------------------------------------------------

def load_budget_profiles(path: str | Path) -> dict[str, BudgetProfile]:
    """Load and validate all budget profiles from a YAML file (v2 §7.1)."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    raw = data.get("profiles", {})
    if not isinstance(raw, dict):
        raise ValueError("'profiles' must be a mapping")
    out: dict[str, BudgetProfile] = {}
    for pid, entry in raw.items():
        profile = BudgetProfile.model_validate(entry)
        if profile.profile_id != pid:
            raise ValueError(f"profile key {pid!r} does not match profile_id {profile.profile_id!r}")
        out[pid] = profile
    return out


# --- Default locations ------------------------------------------------------

def default_config_dir() -> Path:
    """Repo-root ``config/`` directory (eos/sandbox/registry.py -> parents[2] == repo root)."""
    return Path(__file__).resolve().parents[2] / "config"


def load_default_runner_registry() -> RunnerRegistry:
    return RunnerRegistry.from_yaml(default_config_dir() / "runner_registry.yaml")


def load_default_budget_profiles() -> dict[str, BudgetProfile]:
    return load_budget_profiles(default_config_dir() / "budget_profiles.yaml")
