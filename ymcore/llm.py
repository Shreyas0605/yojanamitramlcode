"""
LLM provider abstraction with strict structured output.

* Gemini is the primary provider; NVIDIA (OpenAI-compatible) is the automatic fallback.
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
NVIDIA_API_KEY        NVIDIA NIM key (required for the NVIDIA provider)
YM_NVIDIA_MODEL       default: $NVIDIA_MODEL or "mistralai/mistral-nemotron"
YM_NVIDIA_THINKING    "1" to keep the model's reasoning mode on (slower)
YM_LLM_ORDER          provider order, default "gemini,nvidia"
YM_LLM_DISABLED       "1" disables all LLM calls (deterministic-only mode)
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional, Type

from pydantic import BaseModel, ValidationError

log = logging.getLogger("ymcore.llm")


class LLMUnavailable(RuntimeError):
    """No provider could return a valid response."""


class _AuthError(RuntimeError):
    pass


class _TransientError(RuntimeError):
    pass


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
            raise _TransientError(msg) from e
        try:
            return resp.text
        except Exception as e:  # blocked / empty candidate
            raise _TransientError(f"empty Gemini response: {e}") from e


class NvidiaProvider(Provider):
    name = "nvidia"

    def __init__(self):
        super().__init__()
        self._client = None
        self._client_key = None
        self._lock = threading.Lock()

    @property
    def model(self) -> str:
        # The eligibility core defaults to a model that benchmarked best for strict structured
        # extraction on this endpoint; NVIDIA_MODEL (used by the chatbot) is not reused on purpose.
        return os.getenv("YM_NVIDIA_MODEL") or "nvidia/nemotron-3.5-super-vl-120b-a12b"

    def configured(self) -> bool:
        return bool(os.getenv("NVIDIA_API_KEY"))

    def _get_client(self):
        key = os.getenv("NVIDIA_API_KEY")
        with self._lock:
            if self._client is None or key != self._client_key:
                from openai import OpenAI
                self._client = OpenAI(base_url="https://integrate.api.nvidia.com/v1",
                                      api_key=key, max_retries=0)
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
            raise _TransientError(msg) from e
        content = (resp.choices[0].message.content or "") if resp.choices else ""
        if not content.strip():
            raise _TransientError("empty NVIDIA response")
        return content


class NvidiaAltProvider(NvidiaProvider):
    """A second NVIDIA model, tried when the primary one keeps producing invalid output."""
    name = "nvidia_alt"

    @property
    def model(self) -> str:
        return os.getenv("YM_NVIDIA_ALT_MODEL") or "nvidia/nemotron-3-ultra-550b-a55b"


_PROVIDERS: dict[str, Provider] = {"gemini": GeminiProvider(), "nvidia": NvidiaProvider(),
                                   "nvidia_alt": NvidiaAltProvider()}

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
    if os.getenv("YM_LLM_DISABLED", "0") == "1":
        return False
    if _test_responder is not None:
        return True
    return any(p.configured() for p in _PROVIDERS.values())


def available() -> bool:
    """True when at least one provider is configured and its circuit is closed."""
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

    order = [s.strip() for s in os.getenv("YM_LLM_ORDER", "gemini,nvidia,nvidia_alt").split(",") if s.strip()]
    for pname in order:
        provider = _PROVIDERS.get(pname)
        if provider is None or not provider.configured():
            continue
        if provider.circuit.is_open():
            errors.append(f"{pname}: circuit open ({provider.circuit.last_error[:80]})")
            continue
        current_prompt = prompt
        for attempt in range(1, max_attempts + 1):
            try:
                raw = provider.complete(system, current_prompt, temperature=temperature,
                                        max_tokens=max_tokens, timeout=timeout, images=images)
            except _AuthError as e:
                provider.circuit.record_failure(str(e), auth=True)
                errors.append(f"{pname}: auth error")
                log.warning("LLM %s auth failure; circuit opened", pname)
                break
            except _TransientError as e:
                provider.circuit.record_failure(str(e))
                errors.append(f"{pname}: {str(e)[:120]}")
                log.warning("LLM %s transient error for %s (attempt %d): %s", pname, purpose, attempt, str(e)[:200])
                if provider.circuit.is_open():
                    break
                time.sleep(min(8.0, 1.5 * attempt))
                continue
            try:
                obj = _validate(raw)
            except (ValidationError, ValueError, json.JSONDecodeError) as e:
                _bump("invalid_output", purpose)
                msg = _format_validation_error(e) if isinstance(e, ValidationError) else str(e)
                errors.append(f"{pname}: invalid output ({msg[:120]})")
                log.info("LLM %s returned invalid output for %s (attempt %d): %s", pname, purpose, attempt,
                         msg[:400].replace("\n", " | "))
                if "nterminated" in msg or "Expecting" in msg or "no JSON" in msg:
                    msg += ("\nYour previous answer was CUT OFF before the JSON ended. Write a much SHORTER answer: "
                            "fewer requirements, shorter descriptions and quotes, no extra text.")
                current_prompt = (prompt + "\n\nYOUR PREVIOUS OUTPUT WAS INVALID:\n" + msg[:1500] +
                                  "\nReturn the corrected, complete JSON object only.")
                continue
            provider.circuit.record_success()
            _bump("ok", purpose)
            return LLMResult(obj, pname, provider.model, attempt, time.time() - t0, raw)
    _bump("failures", purpose)
    raise LLMUnavailable("; ".join(errors) or "no provider configured")
