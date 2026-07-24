"""Policy engine (EOS-011): the only module that approves and applies a mutation. Default deny."""

from __future__ import annotations

from .engine import PolicyEngine

__all__ = ["PolicyEngine"]
