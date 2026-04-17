"""
GLM Service Layer — core reasoning engine.

This is the architectural centrepiece of the product.
If this module is removed, the system cannot produce meaningful
recommendations or explanations. Everything upstream (routers) and
downstream (cache, DB) exists to serve GLM's reasoning.

Responsibilities:
    1. Construct prompts (system + few-shot + user data)
    2. Apply input guardrails (truncate, chunk, validate)
    3. Call the Z.AI GLM API (OpenAI-compatible)
    4. Parse structured JSON output
    5. Retry on transient failure
    6. Fall back gracefully when the model misbehaves
    7. Cache repeated queries to control token cost

Model: glm-4.6 (configurable via ZAI_MODEL env).
Endpoint: https://api.z.ai/api/paas/v4/chat/completions
"""
from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from typing import Any

from openai import APIError, APITimeoutError, OpenAI, RateLimitError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import Settings, get_settings
from app.services.cache import LRUCache

logger = logging.getLogger(__name__)


# ---- Domain types ----
@dataclass(frozen=True)
class GLMResult:
    """Typed envelope returned by the service. Never raw strings."""
    ok: bool
    data: dict[str, Any] | None
    error: str | None = None
    cached: bool = False
    model: str | None = None


# ---- Guardrails ----
class InputGuardrail:
    """Defensive preprocessing before hitting the model."""

    @staticmethod
    def truncate(text: str, max_chars: int) -> tuple[str, bool]:
        """
        Truncate oversized text. Returns (text, was_truncated).

        We truncate rather than reject because invoice histories can be
        legitimately large; we prefer to give GLM the most recent data
        and let the user know.
        """
        if len(text) <= max_chars:
            return text, False
        # Keep the TAIL (most recent is usually most relevant for cash flow)
        return text[-max_chars:], True

    @staticmethod
    def validate_user_data(payload: dict[str, Any]) -> None:
        """Light sanity checks. Raises ValueError on bad input."""
        if not isinstance(payload, dict):
            raise ValueError("Payload must be a dict")
        if not payload:
            raise ValueError("Payload is empty — nothing to reason about")


# ---- The service ----
class GLMService:
    """
    Thin, testable wrapper around the Z.AI GLM API.

    Usage:
        svc = GLMService()
        result = svc.reason(
            system_prompt="You are a cash flow advisor...",
            user_payload={"invoices": [...], "messages": [...]},
            task="recommend_chase_priority",
        )
        if result.ok:
            use(result.data)
        else:
            show_fallback_to_user()
    """

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._client = OpenAI(
            api_key=self.settings.zai_api_key,
            base_url=self.settings.zai_base_url,
            timeout=self.settings.glm_timeout_seconds,
        )
        self._cache: LRUCache = LRUCache(
            ttl_seconds=self.settings.glm_cache_ttl_seconds
        )

    # ---- Public API ----
    def reason(
        self,
        system_prompt: str,
        user_payload: dict[str, Any],
        task: str,
        few_shot: list[dict[str, str]] | None = None,
    ) -> GLMResult:
        """
        Run one reasoning call. Returns a typed result — never throws
        for business errors; only for programmer errors.
        """
        try:
            InputGuardrail.validate_user_data(user_payload)
        except ValueError as e:
            return GLMResult(ok=False, data=None, error=f"bad_input: {e}")

        # Serialize payload, then truncate for token safety.
        serialized = json.dumps(user_payload, ensure_ascii=False, default=str)
        serialized, was_truncated = InputGuardrail.truncate(
            serialized, self.settings.glm_max_input_chars
        )

        # Cache lookup — deterministic hash of (system, task, serialized).
        cache_key = self._cache_key(system_prompt, task, serialized)
        cached = self._cache.get(cache_key)
        if cached is not None:
            return GLMResult(
                ok=True, data=cached, cached=True, model=self.settings.zai_model
            )

        # Build messages.
        messages: list[dict[str, str]] = [
            {"role": "system", "content": system_prompt}
        ]
        if few_shot:
            messages.extend(few_shot)

        user_content = self._format_user_content(task, serialized, was_truncated)
        messages.append({"role": "user", "content": user_content})

        # Call model with retries.
        try:
            raw = self._call_model_with_retry(messages)
        except Exception as e:
            logger.exception("GLM call failed after retries: %s", e)
            return GLMResult(
                ok=False,
                data=None,
                error=f"model_unreachable: {type(e).__name__}",
                model=self.settings.zai_model,
            )

        # Parse structured JSON output.
        parsed = self._safe_parse_json(raw)
        if parsed is None:
            logger.warning("GLM returned unparseable output: %r", raw[:200])
            return GLMResult(
                ok=False,
                data=None,
                error="unparseable_output",
                model=self.settings.zai_model,
            )

        # Cache success.
        self._cache.set(cache_key, parsed)

        return GLMResult(
            ok=True, data=parsed, cached=False, model=self.settings.zai_model
        )

    # ---- Internals ----
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.5, min=0.5, max=4),
        retry=retry_if_exception_type(
            (APITimeoutError, RateLimitError, APIError)
        ),
        reraise=True,
    )
    def _call_model_with_retry(self, messages: list[dict[str, str]]) -> str:
        """
        Call the GLM endpoint with exponential backoff on transient errors.
        Uses response_format=json_object to force structured output.
        """
        response = self._client.chat.completions.create(
            model=self.settings.zai_model,
            messages=messages,
            temperature=self.settings.glm_temperature,
            max_tokens=self.settings.glm_max_tokens,
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content or ""

    @staticmethod
    def _format_user_content(task: str, payload_json: str, truncated: bool) -> str:
        """Wrap the user payload with task framing so GLM stays on track."""
        suffix = (
            "\n\nNOTE: Input was truncated to fit context. "
            "Reason from the most recent data available."
            if truncated
            else ""
        )
        return (
            f"TASK: {task}\n\n"
            f"DATA:\n{payload_json}\n"
            f"{suffix}\n\n"
            "Return ONLY valid JSON matching the schema described in the system prompt. "
            "Do not include any prose outside the JSON."
        )

    @staticmethod
    def _safe_parse_json(raw: str) -> dict[str, Any] | None:
        """
        Parse model output as JSON.
        GLM sometimes wraps output in ```json fences — strip those.
        """
        if not raw:
            return None
        text = raw.strip()
        if text.startswith("```"):
            # Strip fenced blocks: ```json ... ``` or ``` ... ```
            text = text.strip("`")
            if text.lower().startswith("json"):
                text = text[4:]
            text = text.strip()
        try:
            parsed = json.loads(text)
            if not isinstance(parsed, dict):
                return None
            return parsed
        except json.JSONDecodeError:
            return None

    @staticmethod
    def _cache_key(system_prompt: str, task: str, payload: str) -> str:
        """Stable hash for cache lookups."""
        h = hashlib.sha256()
        h.update(system_prompt.encode("utf-8"))
        h.update(b"|")
        h.update(task.encode("utf-8"))
        h.update(b"|")
        h.update(payload.encode("utf-8"))
        return h.hexdigest()
