"""Secret redaction for the trace store (REQ-SEC-010 / REQ-DATA-006).

Defense-in-depth: schemas already reject secret-bearing metadata *keys*; this additionally
scrubs secret-looking *values* (bearer tokens, sk- API keys) and any value under a secret key,
before anything is written to durable storage.
"""

from __future__ import annotations

import re
from typing import Any

SECRET_KEYS = {"api_key", "apikey", "secret", "password", "authorization", "bearer", "token"}
REDACTED = "***REDACTED***"

_BEARER = re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]+")
_APIKEY = re.compile(r"\bsk-[A-Za-z0-9]{6,}\b")


def redact_string(value: str) -> str:
    value = _BEARER.sub("Bearer " + REDACTED, value)
    value = _APIKEY.sub(REDACTED, value)
    return value


def redact(value: Any) -> Any:
    """Recursively redact secrets in dicts/lists/strings. Returns a new structure."""
    if isinstance(value, dict):
        out: dict[Any, Any] = {}
        for key, item in value.items():
            if isinstance(key, str) and key.strip().lower() in SECRET_KEYS:
                out[key] = REDACTED
            else:
                out[key] = redact(item)
        return out
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, str):
        return redact_string(value)
    return value


def contains_secret(text: str) -> bool:
    """True if a bearer token or sk- key is still present (used by tests / assertions)."""
    return bool(_BEARER.search(text) or _APIKEY.search(text))
