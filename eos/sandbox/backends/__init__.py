"""Sandbox backends (EOS-008): Docker (compliant, OS-level) and Fake (non-executing test double)."""

from __future__ import annotations

from .docker import DockerBackend
from .fake import FakeSandboxBackend

__all__ = ["DockerBackend", "FakeSandboxBackend"]
