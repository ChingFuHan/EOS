"""EOS-008: Hard-Stop when no backend, allowlist, non-executing fake, compliant docker args."""

from __future__ import annotations

import pytest

from eos.sandbox import (
    DockerBackend,
    FakeSandboxBackend,
    SandboxLimits,
    SandboxResult,
    SandboxRunner,
    SandboxUnavailableError,
    UnknownRunnerError,
    load_default_runner_registry,
)
from eos.sandbox.runner import detect_backend

RUNNER_ID = "python_pytest_pure_function_v1"
FILES = {"candidate.py": "def solve(x):\n    return x\n"}


def _registry():
    return load_default_runner_registry()


# --- Hard Stop when no trusted backend (key acceptance) ---------------------

def test_no_backend_hard_stops():
    runner = SandboxRunner(_registry(), backend=None)
    with pytest.raises(SandboxUnavailableError):
        runner.run_candidate(RUNNER_ID, FILES)


def test_unavailable_backend_hard_stops():
    class Down(FakeSandboxBackend):
        def available(self) -> bool:
            return False

    runner = SandboxRunner(_registry(), backend=Down())
    with pytest.raises(SandboxUnavailableError):
        runner.run_candidate(RUNNER_ID, FILES)


# --- allowlist --------------------------------------------------------------

def test_unknown_runner_rejected_before_execution():
    runner = SandboxRunner(_registry(), backend=FakeSandboxBackend())
    with pytest.raises(UnknownRunnerError):
        runner.run_candidate("not_a_runner", FILES)


# --- fake backend never executes candidate code -----------------------------

def test_fake_backend_does_not_execute_code():
    # If this code were executed it would raise; the fake must NOT run it.
    poison = {"candidate.py": "raise RuntimeError('should never run')\n"}
    runner = SandboxRunner(_registry(), backend=FakeSandboxBackend())
    result = runner.run_candidate(RUNNER_ID, poison)
    assert result.executed is False
    assert result.backend == "fake"


def test_fake_backend_returns_declared_result():
    canned = SandboxResult(backend="fake", exit_code=0, stdout="2 passed")
    runner = SandboxRunner(_registry(), backend=FakeSandboxBackend(canned))
    result = runner.run_candidate(RUNNER_ID, FILES)
    assert result.stdout == "2 passed"
    assert result.executed is False


def test_fake_is_not_formal_execution_capable():
    assert FakeSandboxBackend.FORMAL_EXECUTION_CAPABLE is False


# --- docker backend: compliant argument profile (no daemon needed) ----------

def test_docker_run_args_are_compliant():
    backend = DockerBackend()
    args = backend.build_run_args(["python", "-m", "pytest"], SandboxLimits(), src_dir="/tmp/x")
    joined = " ".join(args)
    assert "--network none" in joined          # no network (REQ-SEC-003)
    assert "--read-only" in joined             # read-only root fs
    assert "--memory" in joined                # memory limit
    assert "--pids-limit" in joined            # process limit
    assert backend.FORMAL_EXECUTION_CAPABLE is True


def test_docker_available_returns_bool():
    # Daemon is down in this environment; must not raise, just report a bool.
    assert isinstance(DockerBackend().available(), bool)


def test_detect_backend_without_docker_is_none_or_fake():
    assert detect_backend() is None or hasattr(detect_backend(allow_fake=True), "run")
