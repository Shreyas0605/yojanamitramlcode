"""
LLM provider abstraction with strict structured output.

* Provider chain (YM_LLM_ORDER, default "nvidia,gemini,anthropic,nvidia_alt"): NVIDIA NIM first,
  then Gemini, then the Claude API (only when Anthropic credentials exist), then a second
  NVIDIA model. Unconfigured providers are skipped; a provider whose circuit is open is skipped.
* Every call asks for JSON, parses it defensively and validates it against a pydantic
  model. Invalid output is retried with the validation errors fed back to the model.
* A per-provider circuit breaker stops hammering a provider that is failing
  (authentication failures open the circuit for a long time; transient failures briefly).
* Nothing here "fails open": callers receive either a validated object or an
  `LLMUnavailable` exception and must handle uncertainty explicitly.

Environment
-----------
GEMINI_API_KEY        Gemini key (required for the Gemini provider)
YM_GEMINI_MODEL       default "gemini-flash-latest"
NVIDIA_INTEGRATED_API_KEY Dedicated key for integrate.api.nvidia.com (preferred by extraction provider)
NVIDIA_API_KEY        Existing NVIDIA key fallback
YM_NVIDIA_MODEL       default: $NVIDIA_MODEL or "mistralai/mistral-nemotron"
YM_NVIDIA_THINKING    "1" to keep the model's reasoning mode on (slower)
ANTHROPIC_API_KEY     Claude API key (optional; the Claude tier is skipped without it)
YM_ANTHROPIC_MODEL    default "claude-opus-5-5"
YM_ANTHROPIC_EFFORT   default "high"
YM_LLM_ORDER          provider order, default "nvidia,gemini,anthropic,nvidia_alt"
YM_LLM_DISABLED       "1" disables all LLM calls (deterministic-only mode)
FREELLMAPI_API_KEY    FreeLLMAPI unified key (optional)
YM_FREELLMAPI_BASE_URL OpenAI-compatible FreeLLMAPI URL, default http://127.0.0.1:31415/v1
YM_FREELLMAPI_MODEL   default "auto" (FreeLLMAPI active routing chain)
"""
from __future__ import annotations

import json
import logging
import os
import random
import re
import ssl
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Type

from pydantic import BaseModel, ValidationError

log = logging.getLogger("ymcore.llm")
_provider_keys_seen: dict[str, str | None] = {}
_rate_lock = threading.Lock()
_provider_next_call: dict[str, float] = {}


def _nvidia_api_key() -> str | None:
    """Resolve the NVIDIA credential, allowing isolated workers to pin their own key."""
    if os.getenv("YM_NVIDIA_WORKER_KEY_OVERRIDE") == "1":
        return os.getenv("NVIDIA_API_KEY")
    return os.getenv("NVIDIA_INTEGRATED_API_KEY") or os.getenv("NVIDIA_API_KEY")


def _wait_provider_interval(provider_name: str) -> str | None:
    """Serialize request starts per provider, optionally across worker processes.

    Batch runners may set ``YM_LLM_SHARED_RATE_DB`` so separate worker processes
    reserve globally spaced request slots in SQLite. Without it, retain the
    original in-process limiter.
    """
    shared_db = os.getenv("YM_LLM_SHARED_RATE_DB")
    if shared_db:
        import sqlite3
        from pathlib import Path

        # nvidia_alt uses the same NVIDIA endpoint/quota family as nvidia.
        rate_key = "nvidia" if provider_name in ("nvidia", "nvidia_alt") else provider_name
        interval = max(0.0, float(os.getenv("YM_LLM_MIN_INTERVAL", "0")))
        max_inflight = max(1, int(os.getenv("YM_LLM_MAX_INFLIGHT", "1")))
        lease_seconds = max(120.0, float(os.getenv("YM_LLM_SHARED_LEASE_SECONDS", "300")))
        path = Path(shared_db)
        path.parent.mkdir(parents=True, exist_ok=True)
        token = uuid.uuid4().hex
        try:
            while True:
                with sqlite3.connect(path, timeout=120) as conn:
                    conn.execute("PRAGMA busy_timeout=120000")
                    conn.execute("CREATE TABLE IF NOT EXISTS provider_rate_state "
                                 "(provider TEXT PRIMARY KEY, next_start REAL NOT NULL)")
                    conn.execute("CREATE TABLE IF NOT EXISTS provider_rate_leases "
                                 "(provider TEXT NOT NULL, token TEXT NOT NULL, expires_at REAL NOT NULL, "
                                 "PRIMARY KEY(provider, token))")
                    conn.execute("BEGIN IMMEDIATE")
                    now = time.time()
                    conn.execute("DELETE FROM provider_rate_leases WHERE expires_at<=?", (now,))
                    row = conn.execute("SELECT next_start FROM provider_rate_state WHERE provider=?",
                                       (rate_key,)).fetchone()
                    active = conn.execute("SELECT count(*) FROM provider_rate_leases WHERE provider=?",
                                          (rate_key,)).fetchone()[0]
                    start_at = max(now, float(row[0]) if row else now)
                    if active < max_inflight and start_at <= now:
                        conn.execute("INSERT INTO provider_rate_leases(provider,token,expires_at) "
                                     "VALUES(?,?,?)", (rate_key, token, now + lease_seconds))
                        conn.execute(
                            "INSERT INTO provider_rate_state(provider,next_start) VALUES(?,?) "
                            "ON CONFLICT(provider) DO UPDATE SET next_start=excluded.next_start",
                            (rate_key, now + interval),
                        )
                        conn.commit()
                        return token
                    conn.commit()
                    # Recheck at most once per second so a released in-flight slot
                    # is picked up promptly without coordinating OS events.
                    delay = max(0.05, start_at - now) if active < max_inflight else 1.0
                time.sleep(min(delay, 1.0))
        except sqlite3.Error as exc:
            # Fail closed: a broken shared limiter must not turn into unthrottled
            # cross-process provider traffic.
            raise RuntimeError(f"shared LLM rate limiter unavailable: {type(exc).__name__}") from exc
    interval = max(0.0, float(os.getenv("YM_LLM_MIN_INTERVAL", "0")))
    if interval <= 0:
        return None
    with _rate_lock:
        now = time.monotonic()
        wait = max(0.0, _provider_next_call.get(provider_name, 0.0) - now)
        if wait:
            time.sleep(wait)
        _provider_next_call[provider_name] = time.monotonic() + interval
    return None


def _release_provider_slot(provider_name: str, token: str | None) -> None:
    """Release a cross-process in-flight lease after a provider call finishes."""
    shared_db = os.getenv("YM_LLM_SHARED_RATE_DB")
    if not shared_db or not token:
        return
    import sqlite3
    rate_key = "nvidia" if provider_name in ("nvidia", "nvidia_alt") else provider_name
    try:
        with sqlite3.connect(shared_db, timeout=120) as conn:
            conn.execute("PRAGMA busy_timeout=120000")
            conn.execute("DELETE FROM provider_rate_leases WHERE provider=? AND token=?",
                         (rate_key, token))
    except sqlite3.Error as exc:
        raise RuntimeError(f"shared LLM rate limiter release failed: {type(exc).__name__}") from exc


def _refresh_key_file_and_circuits() -> None:
    """Refresh local credentials and reopen a provider after its key changes."""
    from .key_config import refresh_api_keys
    refresh_api_keys()
    for name, env_names in (("nvidia", ("NVIDIA_INTEGRATED_API_KEY", "NVIDIA_API_KEY")),
                            ("gemini", ("GEMINI_API_KEY",)),
                            ("freellmapi", ("FREELLMAPI_API_KEY",))):
        key = _nvidia_api_key() if name == "nvidia" else next(
            (os.getenv(env_name) for env_name in env_names if os.getenv(env_name)), None)
        if name in _provider_keys_seen and _provider_keys_seen[name] != key:
            provider = _PROVIDERS.get(name)
            if provider is not None:
                provider.circuit.record_success()
        _provider_keys_seen[name] = key


class LLMUnavailable(RuntimeError):
    """No provider could return a valid response."""


class _AuthError(RuntimeError):
    pass


class _TransientError(RuntimeError):
    """Retryable on the same provider (timeouts, 429, 5xx, connection errors)."""

    def __init__(self, msg, category: str = "transient"):
        super().__init__(msg)
        self.category = category


class _SkipProvider(RuntimeError):
    """Not retryable on this provider for this request (bad request, refusal): try the next one."""

    def __init__(self, msg, category: str = "bad_request"):
        super().__init__(msg)
        self.category = category


class _Truncated(RuntimeError):
    """The output hit the token limit before the JSON ended."""


def _classify(msg: str, status=None) -> str:
    low = (msg or "").lower()
    if status == 429 or "rate limit" in low or "too many requests" in low or "quota" in low:
        return "rate_limit"
    if "timed out" in low or "timeout" in low:
        return "timeout"
    if (isinstance(status, int) and status >= 500) or "502" in low or "503" in low or "504" in low \
            or "overloaded" in low:
        return "server_error"
    if "connection" in low:
        return "connection"
    return "transient"


# --------------------------------------------------------------------------- #
# Circuit breaker
# --------------------------------------------------------------------------- #
@dataclass
class _Circuit:
    failures: int = 0
    open_until: float = 0.0
    last_error: str = ""

    def is_open(self) -> bool:
        return time.time() < self.open_until

    def record_success(self):
        self.failures = 0
        self.open_until = 0.0
        self.last_error = ""

    def record_failure(self, err: str, auth: bool = False):
        self.failures += 1
        self.last_error = err[:300]
        if auth:
            self.open_until = time.time() + 3600  # bad key: don't retry for an hour
        elif self.failures >= 3:
            self.open_until = time.time() + 45


# --------------------------------------------------------------------------- #
# Providers
# --------------------------------------------------------------------------- #
class Provider:
    name = "base"

    def __init__(self):
        self.circuit = _Circuit()

    @property
    def model(self) -> str:  # pragma: no cover - overridden
        return ""

    def configured(self) -> bool:  # pragma: no cover - overridden
        return False

    def complete(self, system: str, prompt: str, *, temperature: float,
                 max_tokens: int, timeout: float) -> str:  # pragma: no cover
        raise NotImplementedError


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self):
        super().__init__()
        self._lock = threading.Lock()
        self._configured_key = None

    @property
    def model(self) -> str:
        return os.getenv("YM_GEMINI_MODEL", "gemini-flash-latest")

    def configured(self) -> bool:
        return bool(os.getenv("GEMINI_API_KEY"))

    def complete(self, system, prompt, *, temperature, max_tokens, timeout, images=None):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            import google.generativeai as genai
        key = os.getenv("GEMINI_API_KEY")
        with self._lock:
            if key != self._configured_key:
                genai.configure(api_key=key)
                self._configured_key = key
        model = genai.GenerativeModel(self.model, system_instruction=system or None)
        contents = prompt
        if images:
            contents = [prompt] + [{"mime_type": mime, "data": data} for data, mime in images]
        try:
            resp = model.generate_content(
                contents,
                generation_config={
                    "response_mime_type": "application/json",
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                },
                request_options={"timeout": timeout},
            )
        except Exception as e:  # classify the failure
            msg = str(e)
            low = msg.lower()
            if "api key not valid" in low or "permission" in low or "api_key_invalid" in low \
                    or "unauthenticated" in low or "403" in low or "401" in low:
                raise _AuthError(msg) from e
            if "400" in low and "invalid" in low:
                raise _SkipProvider(msg) from e
            raise _TransientError(msg, _classify(msg)) from e
        try:
            cand = resp.candidates[0] if getattr(resp, "candidates", None) else None
            if cand is not None and str(getattr(cand, "finish_reason", "")).upper().endswith("MAX_TOKENS"):
                raise _Truncated("Gemini output hit the token limit")
            return resp.text
        except _Truncated:
            raise
        except Exception as e:  # blocked / empty candidate
            raise _SkipProvider(f"empty or blocked Gemini response: {e}", "refusal") from e


class NvidiaProvider(Provider):
    name = "nvidia"

    def __init__(self):
        super().__init__()
        self._client = None
        self._client_key = None
        self._http_client = None
        self._lock = threading.Lock()

    @property
    def model(self) -> str:
        # The eligibility core defaults to a model that benchmarked best for strict structured
        # extraction on this endpoint; NVIDIA_MODEL (used by the chatbot) is not reused on purpose.
        return os.getenv("YM_NVIDIA_MODEL") or "nvidia/nemotron-3.5-super-vl-120b-a12b"

    def configured(self) -> bool:
        return bool(_nvidia_api_key())

    def _get_client(self):
        key = _nvidia_api_key()
        with self._lock:
            if self._client is None or key != self._client_key:
                import httpx
                from openai import OpenAI
                import truststore

                # On Windows, OpenAI/httpx's bundled CA set may not include roots
                # trusted by the OS (for example, managed TLS inspection roots).
                # Use the platform trust store while keeping certificate checks on.
                if self._client is not None:
                    self._client.close()
                self._http_client = httpx.Client(
                    verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
                self._client = OpenAI(base_url="https://integrate.api.nvidia.com/v1",
                                      api_key=key, max_retries=0,
                                      http_client=self._http_client)
                self._client_key = key
            return self._client

    def complete(self, system, prompt, *, temperature, max_tokens, timeout, images=None):
        client = self._get_client()
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        model = self.model
        if images:
            import base64
            parts = [{"type": "text", "text": prompt}]
            for data, mime in images:
                parts.append({"type": "image_url",
                              "image_url": {"url": f"data:{mime};base64,{base64.b64encode(data).decode()}"}})
            messages.append({"role": "user", "content": parts})
            model = os.getenv("YM_NVIDIA_VISION_MODEL", "nvidia/nemotron-3.5-super-vl-120b-a12b")
        else:
            messages.append({"role": "user", "content": prompt})
        extra = None
        if os.getenv("YM_NVIDIA_THINKING", "0") != "1":
            extra = {"chat_template_kwargs": {"enable_thinking": False}}
        try:
            resp = client.with_options(timeout=timeout).chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
                extra_body=extra,
            )
        except Exception as e:
            msg = str(e)
            status = getattr(e, "status_code", None)
            if status in (401, 403) or "unauthorized" in msg.lower() or "invalid api key" in msg.lower():
                raise _AuthError(msg) from e
            if status in (400, 404, 413, 422):
                raise _SkipProvider(msg) from e
            raise _TransientError(msg, _classify(msg, status)) from e
        choice = resp.choices[0] if resp.choices else None
        content = (choice.message.content or "") if choice else ""
        if choice is not None and getattr(choice, "finish_reason", None) == "length":
            raise _Truncated("NVIDIA output hit the token limit")
        if not content.strip():
            raise _TransientError("empty NVIDIA response", "empty")
        return content


class NvidiaAltProvider(NvidiaProvider):
    """A second NVIDIA model, tried when the primary one keeps producing invalid output."""
    name = "nvidia_alt"

    @property
    def model(self) -> str:
        return os.getenv("YM_NVIDIA_ALT_MODEL") or "nvidia/nemotron-3-ultra-550b-a55b"


class DeepSeekProvider(Provider):
    """DeepSeek OpenAI-compatible chat completions.

    Official API: base URL https://api.deepseek.com; JSON output is supported.
    Default model is the current official `deepseek-flash` (override with YM_DEEPSEEK_MODEL).
    """
    name = "deepseek"

    def __init__(self):
        super().__init__()
        self._client = None
        self._client_key = None
        self._http_client = None
        self._lock = threading.Lock()

    @property
    def model(self) -> str:
        return os.getenv("YM_DEEPSEEK_MODEL") or "deepseek-flash"

    def configured(self) -> bool:
        return bool(os.getenv("DEEPSEEK_API_KEY"))

    def _get_client(self):
        key = os.getenv("DEEPSEEK_API_KEY")
        with self._lock:
            if self._client is None or key != self._client_key:
                import httpx
                from openai import OpenAI
                import truststore
                if self._client is not None:
                    self._client.close()
                self._http_client = httpx.Client(
                    verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
                self._client = OpenAI(base_url="https://api.deepseek.com", api_key=key,
                                      max_retries=0, http_client=self._http_client)
                self._client_key = key
            return self._client

    def complete(self, system, prompt, *, temperature, max_tokens, timeout, images=None):
        if images:
            raise _SkipProvider("DeepSeek pilot adapter does not support images", "images")
        client = self._get_client()
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        try:
            resp = client.with_options(timeout=timeout).chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
        except Exception as e:
            msg = str(e)
            status = getattr(e, "status_code", None)
            if status in (401, 403) or "unauthorized" in msg.lower() or "invalid api key" in msg.lower():
                raise _AuthError(msg) from e
            if status in (400, 404, 413, 422):
                raise _SkipProvider(msg) from e
            raise _TransientError(msg, _classify(msg, status)) from e
        choice = resp.choices[0] if resp.choices else None
        content = (choice.message.content or "") if choice else ""
        if choice is not None and getattr(choice, "finish_reason", None) == "length":
            raise _Truncated("DeepSeek output hit the token limit")
        if not content.strip():
            raise _TransientError("empty DeepSeek response", "empty")
        return content


class FreeLLMAPIProvider(Provider):
    """FreeLLMAPI's OpenAI-compatible chat-completions endpoint."""
    name = "freellmapi"

    def __init__(self):
        super().__init__()
        self._client = None
        self._client_key = None
        self._client_base_url = None
        self._http_client = None
        self._lock = threading.Lock()

    @property
    def model(self) -> str:
        return os.getenv("YM_FREELLMAPI_MODEL") or "auto"

    @property
    def base_url(self) -> str:
        return (os.getenv("YM_FREELLMAPI_BASE_URL") or
                "http://127.0.0.1:31415/v1").rstrip("/")

    def configured(self) -> bool:
        return bool(os.getenv("FREELLMAPI_API_KEY", "").strip())

    def _get_client(self):
        key = os.getenv("FREELLMAPI_API_KEY", "").strip()
        base_url = self.base_url
        with self._lock:
            if self._client is None or key != self._client_key or base_url != self._client_base_url:
                import httpx
                from openai import OpenAI
                import truststore
                if self._client is not None:
                    self._client.close()
                self._http_client = httpx.Client(
                    verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT))
                self._client = OpenAI(base_url=base_url, api_key=key, max_retries=0,
                                      http_client=self._http_client)
                self._client_key = key
                self._client_base_url = base_url
            return self._client

    def complete(self, system, prompt, *, temperature, max_tokens, timeout, images=None):
        import base64
        client = self._get_client()
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        if images:
            parts = [{"type": "text", "text": prompt}]
            for data, mime in images:
                encoded = base64.b64encode(data).decode("ascii")
                parts.append({"type": "image_url",
                              "image_url": {"url": f"data:{mime};base64,{encoded}"}})
            messages.append({"role": "user", "content": parts})
        else:
            messages.append({"role": "user", "content": prompt})
        try:
            resp = client.with_options(timeout=timeout).chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
        except Exception as e:
            msg = str(e)
            status = getattr(e, "status_code", None)
            if status in (401, 403) or "unauthorized" in msg.lower() or "invalid api key" in msg.lower():
                raise _AuthError(msg) from e
            if status in (400, 404, 413, 422):
                raise _SkipProvider(msg) from e
            raise _TransientError(msg, _classify(msg, status)) from e
        choice = resp.choices[0] if resp.choices else None
        content = (choice.message.content or "") if choice else ""
        if choice is not None and getattr(choice, "finish_reason", None) == "length":
            raise _Truncated("FreeLLMAPI output hit the token limit")
        if not content.strip():
            raise _TransientError("empty FreeLLMAPI response", "empty")
        return content


class AnthropicProvider(Provider):
    """Claude API through the official Anthropic SDK. Used only when credentials exist
    (ANTHROPIC_API_KEY or ANTHROPIC_AUTH_TOKEN); never assumed."""
    name = "anthropic"

    def __init__(self):
        super().__init__()
        self._client = None
        self._client_key = None
        self._lock = threading.Lock()

    @property
    def model(self) -> str:
        return os.getenv("YM_ANTHROPIC_MODEL") or "claude-opus-5-5"

    def configured(self) -> bool:
        return bool(os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"))

    def _get_client(self):
        key = os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN")
        with self._lock:
            if self._client is None or key != self._client_key:
                import anthropic
                # retries are handled by generate_json (with provenance), not inside the SDK
                self._client = anthropic.Anthropic(max_retries=0)
                self._client_key = key
            return self._client

    def complete(self, system, prompt, *, temperature, max_tokens, timeout, images=None):
        import anthropic
        client = self._get_client()
        content: Any = prompt
        if images:
            import base64
            content = [{"type": "image", "source": {"type": "base64", "media_type": mime,
                                                    "data": base64.standard_b64encode(data).decode()}}
                       for data, mime in images] + [{"type": "text", "text": prompt}]
        # Claude Opus 5.5: thinking is always on (effort is the control) and sampling parameters
        # are not accepted, so `temperature` is not sent. Server-side refusal fallback is enabled.
        kwargs = dict(model=self.model, max_tokens=max(int(max_tokens), 16000),
                      messages=[{"role": "user", "content": content}],
                      output_config={"effort": os.getenv("YM_ANTHROPIC_EFFORT", "high")},
                      betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        if system:
            kwargs["system"] = system
        try:
            resp = client.with_options(timeout=timeout).beta.messages.create(**kwargs)
        except anthropic.AuthenticationError as e:
            raise _AuthError(str(e)) from e
        except anthropic.PermissionDeniedError as e:
            raise _AuthError(str(e)) from e
        except anthropic.RateLimitError as e:
            raise _TransientError(str(e), "rate_limit") from e
        except anthropic.BadRequestError as e:
            raise _SkipProvider(str(e), "bad_request") from e
        except anthropic.APITimeoutError as e:
            raise _TransientError(str(e), "timeout") from e
        except anthropic.APIConnectionError as e:
            raise _TransientError(str(e), "connection") from e
        except anthropic.APIStatusError as e:
            if e.status_code >= 500:
                raise _TransientError(str(e), "server_error") from e
            raise _SkipProvider(str(e), f"http_{e.status_code}") from e
        if resp.stop_reason == "refusal":
            raise _SkipProvider("Claude declined the request", "refusal")
        if resp.stop_reason == "max_tokens":
            raise _Truncated("Claude output hit the token limit")
        text = "".join(getattr(b, "text", "") for b in resp.content if getattr(b, "type", "") == "text")
        if not text.strip():
            raise _TransientError("empty Claude response", "empty")
        return text


_PROVIDERS: dict[str, Provider] = {"nvidia": NvidiaProvider(), "gemini": GeminiProvider(),
                                   "anthropic": AnthropicProvider(), "nvidia_alt": NvidiaAltProvider(),
                                   "deepseek": DeepSeekProvider(), "freellmapi": FreeLLMAPIProvider()}
DEFAULT_ORDER = "nvidia,gemini,anthropic,nvidia_alt"

# Test hook: a callable(system, prompt, purpose) -> str that replaces all providers.
_test_responder: Optional[Callable[[str, str, str], str]] = None


def set_test_responder(fn: Optional[Callable[[str, str, str], str]]):
    """Install (or remove with None) a fake LLM used by the test-suite."""
    global _test_responder
    _test_responder = fn


# --------------------------------------------------------------------------- #
# Telemetry
# --------------------------------------------------------------------------- #
_stats_lock = threading.Lock()
_stats: dict[str, Any] = {"calls": 0, "ok": 0, "invalid_output": 0, "failures": 0, "by_purpose": {}}


def stats() -> dict:
    with _stats_lock:
        out = json.loads(json.dumps(_stats))
    out["providers"] = {
        name: {
            "configured": p.configured(),
            "model": p.model,
            "circuit_open": p.circuit.is_open(),
            "last_error": p.circuit.last_error,
        }
        for name, p in _PROVIDERS.items()
    }
    out["enabled"] = enabled()
    return out


def _bump(key: str, purpose: str):
    with _stats_lock:
        _stats[key] = _stats.get(key, 0) + 1
        bp = _stats["by_purpose"].setdefault(purpose, {})
        bp[key] = bp.get(key, 0) + 1


def enabled() -> bool:
    _refresh_key_file_and_circuits()
    if os.getenv("YM_LLM_DISABLED", "0") == "1":
        return False
    if _test_responder is not None:
        return True
    return any(p.configured() for p in _PROVIDERS.values())


def available() -> bool:
    """True when at least one provider is configured and its circuit is closed."""
    _refresh_key_file_and_circuits()
    if not enabled():
        return False
    if _test_responder is not None:
        return True
    return any(p.configured() and not p.circuit.is_open() for p in _PROVIDERS.values())


# --------------------------------------------------------------------------- #
# JSON parsing helpers
# --------------------------------------------------------------------------- #
_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*|\s*```\s*$", re.IGNORECASE)


def parse_json_text(text: str) -> Any:
    """Parse JSON from a model response, tolerating code fences and leading prose."""
    if text is None:
        raise ValueError("no text")
    t = _FENCE_RE.sub("", text.strip())
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    # Fall back to the outermost JSON object/array in the text.
    starts = [i for i in (t.find("{"), t.find("[")) if i != -1]
    if not starts:
        raise ValueError("no JSON object found")
    start = min(starts)
    closer = "}" if t[start] == "{" else "]"
    end = t.rfind(closer)
    if end <= start:
        raise ValueError("unterminated JSON")
    return json.loads(t[start:end + 1])


def _format_validation_error(err: ValidationError) -> str:
    parts = []
    for e in err.errors()[:12]:
        loc = ".".join(str(x) for x in e.get("loc", ()))
        parts.append(f"- {loc}: {e.get('msg')}")
    return "\n".join(parts)


# --------------------------------------------------------------------------- #
# Main entry point
# --------------------------------------------------------------------------- #
@dataclass
class LLMResult:
    data: Any
    provider: str
    model: str
    attempts: int
    latency_s: float
    raw: str = field(repr=False, default="")
    errors: list = field(default_factory=list)      # provenance: what failed before this success


def generate_json(
    *,
    system: str,
    prompt: str,
    schema: Type[BaseModel],
    purpose: str,
    temperature: float = 0.0,
    max_tokens: int = 8192,
    timeout: float = 90.0,
    max_attempts: int = 3,
    extra_validate: Optional[Callable[[Any], None]] = None,
    images: Optional[list] = None,
    order: Optional[str] = None,
) -> LLMResult:
    """
    Ask the configured providers for JSON matching `schema`.

    `extra_validate(obj)` may raise ValueError for semantic problems; the message is fed
    back to the model on retry, exactly like a schema validation error.
    Raises LLMUnavailable when no provider produced valid output.
    """
    if not enabled():
        raise LLMUnavailable("LLM disabled or no provider configured")

    t0 = time.time()
    errors: list[str] = []
    _bump("calls", purpose)

    def _validate(raw: str):
        obj = parse_json_text(raw)
        model_obj = schema.model_validate(obj)
        if extra_validate:
            extra_validate(model_obj)
        return model_obj

    # --- test responder path --------------------------------------------------
    if _test_responder is not None:
        last = None
        current_prompt = prompt
        for attempt in range(1, max_attempts + 1):
            raw = _test_responder(system, current_prompt, purpose)
            try:
                obj = _validate(raw)
                _bump("ok", purpose)
                return LLMResult(obj, "test", "test", attempt, time.time() - t0, raw)
            except (ValidationError, ValueError) as e:
                last = e
                _bump("invalid_output", purpose)
                msg = _format_validation_error(e) if isinstance(e, ValidationError) else str(e)
                current_prompt = prompt + f"\n\nYOUR PREVIOUS OUTPUT WAS INVALID:\n{msg}\nReturn corrected JSON only."
        _bump("failures", purpose)
        raise LLMUnavailable(f"test responder produced invalid output: {last}")

    _refresh_key_file_and_circuits()
    order = [x.strip() for x in (order or os.getenv("YM_LLM_ORDER", DEFAULT_ORDER)).split(",") if x.strip()]
    rnd = random.Random()
    for pname in order:
        provider = _PROVIDERS.get(pname)
        if provider is None or not provider.configured():
            continue
        if provider.circuit.is_open():
            errors.append(f"{pname}: circuit_open ({provider.circuit.last_error[:80]})")
            continue
        current_prompt = prompt
        tokens = max_tokens
        transient = 0
        attempt = 0
        while attempt < max_attempts:
            attempt += 1
            try:
                slot_token = _wait_provider_interval(pname)
                try:
                    raw = provider.complete(system, current_prompt, temperature=temperature,
                                            max_tokens=tokens, timeout=timeout, images=images)
                finally:
                    _release_provider_slot(pname, slot_token)
            except _AuthError as e:
                provider.circuit.record_failure(str(e), auth=True)
                errors.append(f"{pname}: auth_error")
                log.warning("LLM %s auth failure; circuit opened", pname)
                break
            except _SkipProvider as e:
                errors.append(f"{pname}: {e.category}: {str(e)[:120]}")
                log.warning("LLM %s skipped for %s (%s): %s", pname, purpose, e.category, str(e)[:200])
                break
            except _Truncated as e:
                _bump("invalid_output", purpose)
                errors.append(f"{pname}: truncated at {tokens} tokens")
                tokens = min(int(tokens * 1.6), 32000)
                current_prompt = (prompt + "\n\nYOUR PREVIOUS ANSWER WAS CUT OFF before the JSON ended. Keep EVERY "
                                  "item but write shorter text (short descriptions and quotes, no extra prose).")
                continue
            except _TransientError as e:
                provider.circuit.record_failure(str(e))
                errors.append(f"{pname}: {e.category}: {str(e)[:120]}")
                log.warning("LLM %s %s for %s (attempt %d): %s", pname, e.category, purpose, attempt, str(e)[:200])
                if provider.circuit.is_open():
                    break
                transient += 1
                transient_retries = max(0, int(os.environ.get("YM_LLM_TRANSIENT_RETRIES", "3")))
                if transient <= transient_retries:
                    attempt -= 1             # transient failures don't use up the validation attempts
                else:
                    break
                time.sleep(min(20.0, 2.0 * (2 ** (transient - 1))) * (0.75 + 0.5 * rnd.random()))
                continue
            try:
                obj = _validate(raw)
            except (ValidationError, ValueError, json.JSONDecodeError) as e:
                _bump("invalid_output", purpose)
                msg = _format_validation_error(e) if isinstance(e, ValidationError) else str(e)
                errors.append(f"{pname}: invalid_output ({msg[:120]})")
                log.info("LLM %s returned invalid output for %s (attempt %d): %s", pname, purpose, attempt,
                         msg[:400].replace("\n", " | "))
                if "nterminated" in msg or "Expecting" in msg or "no JSON" in msg:
                    tokens = min(int(tokens * 1.6), 32000)
                    msg += ("\nYour previous answer was CUT OFF before the JSON ended. Keep EVERY item but write "
                            "shorter text (short descriptions and quotes, no extra prose).")
                current_prompt = (prompt + "\n\nYOUR PREVIOUS OUTPUT WAS INVALID:\n" + msg[:2500] +
                                  "\nReturn the corrected, complete JSON object only.")
                continue
            provider.circuit.record_success()
            _bump("ok", purpose)
            return LLMResult(obj, pname, provider.model, attempt, time.time() - t0, raw, list(errors))
    _bump("failures", purpose)
    # "invalid output" = a provider answered but never validly (a real extraction failure);
    # anything else = no provider could be reached (the caller defers and retries later).
    if any("invalid_output" in e or "truncated" in e for e in errors):
        raise LLMUnavailable("produced invalid output: " + "; ".join(errors)[:3000])
    raise LLMUnavailable("; ".join(errors) or "no provider configured")
