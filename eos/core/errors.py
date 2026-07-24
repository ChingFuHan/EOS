"""Core error taxonomy (v2 §16). HardStop is terminal; ResolveError is a resolve-time failure."""

from __future__ import annotations


class EosError(Exception):
    """Base class for EOS core errors."""


class HardStop(EosError):
    """A terminal condition that must stop the experiment (v2 §16, §17.1)."""


class ResolveError(EosError):
    """A recoverable resolve-time validation failure (bad draft / unknown reference)."""
