"""Sandbox subpackage: trusted runner registry (EOS-004) and, later, the sandbox runner (EOS-008)."""

from __future__ import annotations

from .registry import (
    InvalidRunnerError,
    RegisteredRunner,
    RegistryError,
    RunnerRegistry,
    UnknownRunnerError,
    default_config_dir,
    load_budget_profiles,
    load_default_budget_profiles,
    load_default_runner_registry,
)
from .runner import (
    SandboxBackend,
    SandboxLimits,
    SandboxResult,
    SandboxRunner,
    SandboxUnavailableError,
    detect_backend,
)
from .backends import DockerBackend, FakeSandboxBackend

__all__ = [
    "RegistryError",
    "UnknownRunnerError",
    "InvalidRunnerError",
    "RegisteredRunner",
    "RunnerRegistry",
    "default_config_dir",
    "load_budget_profiles",
    "load_default_budget_profiles",
    "load_default_runner_registry",
    "SandboxBackend",
    "SandboxLimits",
    "SandboxResult",
    "SandboxRunner",
    "SandboxUnavailableError",
    "detect_backend",
    "DockerBackend",
    "FakeSandboxBackend",
]
