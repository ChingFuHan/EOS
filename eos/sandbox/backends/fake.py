"""Fake sandbox backend (EOS-008): a NON-EXECUTING test double.

Returns declared results without running any candidate code. It is NOT a security boundary and
NOT valid for real experiments (``FORMAL_EXECUTION_CAPABLE = False``). Used only to test the
orchestration pipeline deterministically (analogous to the Fake model adapter).
"""

from __future__ import annotations

from typing import Callable, ClassVar

from eos.sandbox.runner import SandboxBackend, SandboxLimits, SandboxResult

Responder = Callable[[list[str], dict[str, str]], SandboxResult]


class FakeSandboxBackend(SandboxBackend):
    name: ClassVar[str] = "fake"
    FORMAL_EXECUTION_CAPABLE: ClassVar[bool] = False

    def __init__(self, responder: Responder | SandboxResult | None = None) -> None:
        self._responder = responder

    def available(self) -> bool:
        return True

    def run(self, command: list[str], files: dict[str, str], limits: SandboxLimits) -> SandboxResult:
        # Never executes `files`/`command`. Returns a declared/canned result.
        if callable(self._responder):
            result = self._responder(command, files)
        elif isinstance(self._responder, SandboxResult):
            result = self._responder
        else:
            result = SandboxResult(backend=self.name, exit_code=0, stdout="", executed=False)
        # Force the invariant that nothing was actually executed.
        return result.model_copy(update={"backend": self.name, "executed": False})
