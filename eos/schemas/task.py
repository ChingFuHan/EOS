"""Task and test-suite schemas (v2 §5.4, §11.7, §12.1).

Security: tasks never carry an arbitrary shell command. Execution is described by a
``TestRunnerSpec`` referencing a registered ``runner_id`` (REQ-SEC-001/002). A runtime
``TestSuiteSpec`` must not reference the sealed holdout (REQ-EVAL-007).
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import Field, field_validator, model_validator

from .common import EosModel, FrozenModel

# runner_id / refs are registry keys, not shell — restrict to a safe identifier charset.
_SAFE_ID = re.compile(r"^[A-Za-z0-9._\-]+$")


def _reject_shell(value: str, field: str) -> str:
    if not _SAFE_ID.match(value):
        raise ValueError(
            f"{field} must be a plain registry identifier "
            f"([A-Za-z0-9._-]); arbitrary shell strings are forbidden (REQ-SEC-001)"
        )
    return value


class TestRunnerSpec(FrozenModel):
    """Trusted runner reference (v2 §12.1). ``runner_id`` must exist in the local registry (EOS-004)."""

    runner_id: str
    suite_ref: str | None = None
    runtime_profile_id: str

    @field_validator("runner_id")
    @classmethod
    def _runner_id_safe(cls, v: str) -> str:
        return _reject_shell(v, "runner_id")


class TestSuiteSpec(FrozenModel):
    """Three-layer test suite descriptor (v2 §5.4).

    ``context`` distinguishes the runtime manifest from the offline evaluation manifest.
    In runtime context the sealed holdout reference is forbidden (REQ-EVAL-007).
    """

    context: Literal["runtime", "offline"]
    public_suite_ref: str | None = None
    in_loop_private_suite_ref: str | None = None
    sealed_holdout_suite_ref: str | None = None
    runner_id: str
    language: str = "python"
    runtime_version: str
    resource_profile: str | None = None

    @field_validator("runner_id")
    @classmethod
    def _runner_id_safe(cls, v: str) -> str:
        return _reject_shell(v, "runner_id")

    @model_validator(mode="after")
    def _holdout_only_offline(self) -> "TestSuiteSpec":
        if self.context == "runtime" and self.sealed_holdout_suite_ref is not None:
            raise ValueError(
                "sealed_holdout_suite_ref may exist only in the offline manifest (REQ-EVAL-007)"
            )
        return self


class Task(FrozenModel):
    """A single MVP task: a Python pure-function problem (D-001, v2 §5)."""

    task_id: str
    prompt: str
    public_suite_ref: str
    in_loop_private_suite_ref: str
    test_runner: TestRunnerSpec
    language: str = "python"
    entrypoint: str | None = None

    @model_validator(mode="after")
    def _no_holdout_in_task(self) -> "Task":
        # A runtime Task must not expose any holdout reference (REQ-EVAL-005).
        return self
