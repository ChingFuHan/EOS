"""OpenCode Zen live adapter for Big Pickle (v2 §8, §11.4).

OpenAI-compatible over an injectable ``transport`` so tests never touch the network. The real
default transport uses only the standard library (no new dependency; ``merged §12`` stdlib-first).

Rules honored:
- No credentials -> reported unavailable (never assumed available).
- Missing metadata (version/fingerprint/capabilities) recorded as unavailable / ``None`` (v2 §6.4, §8);
  the underlying stealth model identity is never guessed.
- This is the only ``FORMAL_BENCHMARK_CAPABLE`` adapter (REQ-DATA-009).
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Callable, ClassVar

from eos.schemas.common import AdapterMode, FrozenModel
from eos.schemas.experiment import ModelCapability

from .base import (
    AdapterConfig,
    AvailabilityResult,
    ModelAdapter,
    ModelRequest,
    ModelResponse,
)
from .errors import ProviderUnavailableError

DEFAULT_BASE_URL = os.environ.get("OPENCODE_BASE_URL", "https://api.opencode.zen/v1")
DEFAULT_MODEL_ID = "big-pickle"
API_KEY_ENV = "OPENCODE_API_KEY"


class HttpResponse(FrozenModel):
    status_code: int
    json_body: dict[str, Any] | None = None
    text: str = ""


# transport(method, url, headers, json_body) -> HttpResponse
Transport = Callable[[str, str, dict[str, str], dict[str, Any] | None], HttpResponse]


def urllib_transport(
    method: str, url: str, headers: dict[str, str], json_body: dict[str, Any] | None
) -> HttpResponse:
    """Real transport using stdlib urllib. Exercised only in live mode with credentials."""
    data = json.dumps(json_body).encode("utf-8") if json_body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 (trusted base URL)
            text = resp.read().decode("utf-8")
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                parsed = None
            return HttpResponse(status_code=resp.status, json_body=parsed, text=text)
    except urllib.error.HTTPError as exc:
        return HttpResponse(status_code=exc.code, text=str(exc))
    except (urllib.error.URLError, TimeoutError) as exc:
        raise ProviderUnavailableError(f"transport error: {exc}") from exc


class OpenCodeAdapter(ModelAdapter):
    """Live OpenCode Zen adapter (provider=opencode, model_id=big-pickle by default)."""

    FORMAL_BENCHMARK_CAPABLE: ClassVar[bool] = True

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = DEFAULT_BASE_URL,
        model_id: str = DEFAULT_MODEL_ID,
        transport: Transport | None = None,
        config: AdapterConfig | None = None,
    ) -> None:
        super().__init__(config or AdapterConfig(adapter_mode=AdapterMode.LIVE))
        self.provider = "opencode"
        self.model_id = model_id
        self.base_url = base_url.rstrip("/")
        self._api_key = api_key if api_key is not None else os.environ.get(API_KEY_ENV)
        self._transport = transport or urllib_transport
        self._model_info: dict[str, Any] | None = None

    # --- helpers ------------------------------------------------------------

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}

    def has_credentials(self) -> bool:
        return bool(self._api_key)

    def _models_url(self) -> str:
        return f"{self.base_url}/models"

    def _chat_url(self) -> str:
        return f"{self.base_url}/chat/completions"

    def model_info(self) -> dict[str, Any]:
        """Fetch and cache the model entry from the /models endpoint. {} if unavailable."""
        if self._model_info is not None:
            return self._model_info
        if not self.has_credentials():
            self._model_info = {}
            return self._model_info
        try:
            resp = self._transport("GET", self._models_url(), self._headers(), None)
        except ProviderUnavailableError:
            self._model_info = {}
            return self._model_info
        info: dict[str, Any] = {}
        if resp.status_code == 200 and resp.json_body:
            entries = resp.json_body.get("data", resp.json_body.get("models", []))
            for entry in entries or []:
                if entry.get("id") == self.model_id or entry.get("model_id") == self.model_id:
                    info = entry
                    break
        self._model_info = info
        return info

    def pricing_snapshot(self) -> dict[str, Any] | None:
        return self.model_info().get("pricing")

    @property
    def resolved_model_version(self) -> str | None:
        return self.model_info().get("version")

    @property
    def resolved_model_fingerprint(self) -> str | None:
        return self.model_info().get("fingerprint")

    # --- contract -----------------------------------------------------------

    def generate(self, request: ModelRequest) -> ModelResponse:
        if not self.has_credentials():
            raise ProviderUnavailableError("no OpenCode Zen credentials in environment")
        payload: dict[str, Any] = {
            "model": self.model_id,
            "messages": [m.model_dump(mode="json") for m in request.messages],
            **request.generation_parameters,
        }
        if request.max_output_tokens is not None:
            payload["max_tokens"] = request.max_output_tokens
        resp = self._transport("POST", self._chat_url(), self._headers(), payload)
        if resp.status_code != 200 or not resp.json_body:
            raise ProviderUnavailableError(f"generate failed: HTTP {resp.status_code}")
        body = resp.json_body
        choice = (body.get("choices") or [{}])[0]
        text = (choice.get("message") or {}).get("content", "")
        usage = body.get("usage") or {}
        return ModelResponse(
            text=text,
            model_id=self.model_id,
            adapter_mode=self.mode,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
            request_count=1,
            finish_reason=choice.get("finish_reason"),
            raw=body,
        )

    def probe(self) -> ModelCapability:
        """Capability snapshot. Unknown fields stay None (unavailable) — never assumed (v2 §8)."""
        info = self.model_info()
        caps = info.get("capabilities", {}) if isinstance(info, dict) else {}

        def flag(name: str) -> bool | None:
            return caps.get(name) if name in caps else None

        return ModelCapability(
            supports_seed=flag("seed"),
            supports_structured_output=flag("structured_output"),
            supports_tool_calling=flag("tool_calling"),
            reports_token_usage=flag("token_usage"),
            fingerprint_available=(self.resolved_model_fingerprint is not None) or None,
            raw=caps if isinstance(caps, dict) else {},
        )

    def healthcheck(self) -> AvailabilityResult:
        if not self.has_credentials():
            return AvailabilityResult(
                available=False, provider=self.provider, model_id=self.model_id,
                error="no credentials",
            )
        try:
            resp = self._transport("GET", self._models_url(), self._headers(), None)
        except ProviderUnavailableError as exc:
            return AvailabilityResult(
                available=False, provider=self.provider, model_id=self.model_id, error=str(exc),
            )
        return AvailabilityResult(
            available=resp.status_code == 200,
            provider=self.provider,
            model_id=self.model_id,
            detail=f"HTTP {resp.status_code}",
            error=None if resp.status_code == 200 else f"HTTP {resp.status_code}",
        )
