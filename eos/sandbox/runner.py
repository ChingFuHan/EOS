"""Sandbox runner and backend contract (EOS-008; v2 §11.6, D-016).

The runner never executes untrusted candidate code in-process (no eval/exec). Execution is
delegated to a trusted backend. If no trusted backend is available, the runner Hard-Stops
rather than running arbitrary Python (REQ-SEC-004). An AST guard is never presented as a
sandbox (D-015): the only execution paths are real OS-level backends, or the non-executing
Fake backend used purely as a test double (``FORMAL_EXECUTION_CAPABLE = False``).
"""

from __future__ import annotations

import abc
from typing import ClassVar

from eos.core.errors import HardStop
from eos.sandbox.registry import RunnerRegistry
from eos.schemas.common import FrozenModel


class SandboxUnavailableError(HardStop):
    """No trusted sandbox backend is available — untrusted code must not run (REQ-SEC-004)."""


class SandboxLimits(FrozenModel):
    """Resource/isolation limits applied to a sandboxed execution (v2 §11.6)."""

    cpu_seconds: int = 5
    memory_bytes: int = 256 * 1024 * 1024
    max_processes: int = 64
    wall_clock_seconds: int = 10
    file_size_bytes: int = 10 * 1024 * 1024
    no_network: bool = True
    read_only_rootfs: bool = True


class SandboxResult(FrozenModel):
    """Outcome of a sandboxed execution."""

    backend: str
    exit_code: int
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False
    duration_seconds: float = 0.0
    executed: bool = True  # False when produced by a non-executing test double


class SandboxBackend(abc.ABC):
    """A trusted execution backend."""

    name: ClassVar[str] = "abstract"
    #: Only a real OS-level backend may execute untrusted code for real experiments.
    FORMAL_EXECUTION_CAPABLE: ClassVar[bool] = False

    @abc.abstractmethod
    def available(self) -> bool: ...

    @abc.abstractmethod
    def run(self, command: list[str], files: dict[str, str], limits: SandboxLimits) -> SandboxResult: ...


class SandboxRunner:
    """Validates the runner against the allowlist, then delegates to a trusted backend."""

    def __init__(self, registry: RunnerRegistry, backend: SandboxBackend | None) -> None:
        self.registry = registry
        self.backend = backend

    def run_candidate(
        self,
        runner_id: str,
        files: dict[str, str],
        limits: SandboxLimits | None = None,
    ) -> SandboxResult:
        # 1. allowlist: only a registered runner may execute (REQ-SEC-001/002).
        runner = self.registry.get(runner_id)  # raises UnknownRunnerError
        # 2. no trusted backend -> Hard Stop; never fall back to in-process exec (REQ-SEC-004, D-015).
        if self.backend is None or not self.backend.available():
            raise SandboxUnavailableError(
                "no trusted sandbox backend available; refusing to execute untrusted code"
            )
        if limits is None:
            limits = SandboxLimits(wall_clock_seconds=runner.default_timeout_seconds)
        # 3. delegate to the trusted backend (fixed command from the registry).
        return self.backend.run(list(runner.command), files, limits)


def detect_backend(*, allow_fake: bool = False) -> SandboxBackend | None:
    """Return the preferred available trusted backend, or None (caller Hard-Stops).

    Order: Docker (fully compliant: --network none --read-only --memory --pids-limit) if the
    daemon is up. A non-executing Fake backend is returned only when explicitly allowed (tests).
    """
    from eos.sandbox.backends.docker import DockerBackend

    docker = DockerBackend()
    if docker.available():
        return docker
    if allow_fake:
        from eos.sandbox.backends.fake import FakeSandboxBackend

        return FakeSandboxBackend()
    return None
