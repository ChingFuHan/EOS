"""Docker sandbox backend (EOS-008; v2 §11.6).

The compliant execution target: no network, read-only root filesystem, memory/CPU/PID limits,
a writable tmpfs workdir, a fixed image, and a wall-clock timeout. Requires a running Docker
daemon; when the daemon is down, ``available()`` is False and the runner Hard-Stops instead.
"""

from __future__ import annotations

import shlex
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import ClassVar

from eos.sandbox.runner import SandboxBackend, SandboxLimits, SandboxResult

DEFAULT_IMAGE = "python:3.11-slim"


class DockerBackend(SandboxBackend):
    name: ClassVar[str] = "docker"
    FORMAL_EXECUTION_CAPABLE: ClassVar[bool] = True

    def __init__(self, image: str = DEFAULT_IMAGE, docker_cli: str = "docker") -> None:
        self.image = image
        self.docker_cli = docker_cli

    def available(self) -> bool:
        try:
            proc = subprocess.run(
                [self.docker_cli, "info", "--format", "{{.ServerVersion}}"],
                capture_output=True, text=True, timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return proc.returncode == 0 and bool(proc.stdout.strip())

    def build_run_args(self, command: list[str], limits: SandboxLimits, src_dir: str) -> list[str]:
        """Construct the ``docker run`` argument vector for the compliant profile."""
        args = [self.docker_cli, "run", "--rm"]
        args += ["--network", "none" if limits.no_network else "bridge"]
        if limits.read_only_rootfs:
            args += ["--read-only"]
        args += ["--memory", str(limits.memory_bytes), "--memory-swap", str(limits.memory_bytes)]
        args += ["--cpus", "1.0", "--pids-limit", str(limits.max_processes)]
        args += ["--tmpfs", "/work:rw,exec,size=64m", "-w", "/work"]
        args += ["-v", f"{src_dir}:/src:ro"]
        inner = f"cp -r /src/. /work && {shlex.join(command)}"
        args += [self.image, "sh", "-c", inner]
        return args

    def run(self, command: list[str], files: dict[str, str], limits: SandboxLimits) -> SandboxResult:
        with TemporaryDirectory(prefix="eos-sandbox-") as src_dir:
            for name, content in files.items():
                target = Path(src_dir) / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            argv = self.build_run_args(command, limits, src_dir)
            started = time.monotonic()
            try:
                proc = subprocess.run(
                    argv, capture_output=True, text=True, timeout=limits.wall_clock_seconds,
                )
            except subprocess.TimeoutExpired as exc:
                return SandboxResult(
                    backend=self.name, exit_code=124, stdout=exc.stdout or "",
                    stderr=(exc.stderr or "") + "\n[timed out]", timed_out=True,
                    duration_seconds=time.monotonic() - started,
                )
            return SandboxResult(
                backend=self.name, exit_code=proc.returncode, stdout=proc.stdout,
                stderr=proc.stderr, duration_seconds=time.monotonic() - started,
            )
