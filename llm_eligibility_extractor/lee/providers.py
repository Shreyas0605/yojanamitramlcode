"""
Provider-independent LLM adapters. Configuration comes from the environment (never hard-coded keys):

  LLM_PROVIDER      nvidia | anthropic | openai | gemini
  LLM_MODEL         model id (defaults per provider below)
  LLM_API_KEY       key; falls back to the provider's usual variable (NVIDIA_API_KEY, ANTHROPIC_API_KEY,
                    OPENAI_API_KEY, GEMINI_API_KEY) read from the environment or the project .env
  LLM_MAX_CONCURRENCY, LLM_MAX_RETRIES, LLM_TIMEOUT_S, LLM_MAX_OUTPUT_TOKENS, LLM_MIN_INTERVAL_S
  LLM_PRICE_INPUT_PER_MTOK / LLM_PRICE_OUTPUT_PER_MTOK   (USD; override the built-in table)

Every call returns text + token usage + latency. Keys are never logged. Retries use exponential backoff with
jitter on rate limits, timeouts and 5xx errors; invalid JSON is handled by the caller (pipeline).
"""
from __future__ import annotations

import json
import os
import random
import threading
import time
from dataclasses import dataclass

# OpenAI and Gemini have no default: set LLM_MODEL explicitly (model ids change; none is guessed here)
DEFAULT_MODELS = {"nvidia": "nvidia/nemotron-3.5-super-vl-120b-a12b", "anthropic": "claude-opus-5-5",
                  "openai": None, "gemini": None}
KEY_VARS = {"nvidia": "NVIDIA_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY",
            "gemini": "GEMINI_API_KEY"}
# USD per million tokens (input, output). Verify before a paid run; override with LLM_PRICE_* variables.
PRICES = {("anthropic", "claude-opus-5-5"): (4.0, 20.0), ("anthropic", "claude-sonnet-5-5"): (2.0, 10.0),
          ("nvidia", "*"): (0.0, 0.0)}


@dataclass
class Result:
    text: str
    input_tokens: int
    output_tokens: int
    latency_s: float
    model: str
    provider: str
    attempts: int


class ProviderError(Exception):
    pass


class Truncated(Exception):
    """The reply hit the output-token cap (not retryable with the same settings)."""


def _env_file_value(name: str) -> str | None:
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for fn in (os.path.join(root, "api_keys.env"), os.path.join(root, ".env")):
        if os.path.exists(fn):
            for line in open(fn, encoding="utf-8", errors="ignore"):
                if line.strip().startswith(f"{name}="):
                    v = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if v:
                        return v
    return None


def price(provider: str, model: str) -> tuple:
    if os.getenv("LLM_PRICE_INPUT_PER_MTOK") or os.getenv("LLM_PRICE_OUTPUT_PER_MTOK"):
        return float(os.getenv("LLM_PRICE_INPUT_PER_MTOK", "0")), float(os.getenv("LLM_PRICE_OUTPUT_PER_MTOK", "0"))
    return PRICES.get((provider, model)) or PRICES.get((provider, "*")) or (None, None)


class Provider:
    name = "base"

    def __init__(self, model: str | None = None, api_key: str | None = None):
        self.model = model or os.getenv("LLM_MODEL") or DEFAULT_MODELS[self.name]
        if not self.model:
            raise ProviderError(f"set LLM_MODEL for provider {self.name}")
        self.api_key = api_key or os.getenv("LLM_API_KEY") or os.getenv(KEY_VARS[self.name]) or _env_file_value(KEY_VARS[self.name])
        if not self.api_key:
            raise ProviderError(f"no API key for {self.name}: set LLM_API_KEY or {KEY_VARS[self.name]}")
        self.max_retries = int(os.getenv("LLM_MAX_RETRIES", "6"))
        self.timeout = float(os.getenv("LLM_TIMEOUT_S", "300"))
        self.max_out = int(os.getenv("LLM_MAX_OUTPUT_TOKENS", "16000"))
        self.min_interval = float(os.getenv("LLM_MIN_INTERVAL_S", "0"))
        self._sem = threading.BoundedSemaphore(int(os.getenv("LLM_MAX_CONCURRENCY", "4")))
        self._lock, self._last = threading.Lock(), 0.0

    def _pace(self):
        if self.min_interval <= 0:
            return
        with self._lock:
            wait = self._last + self.min_interval - time.time()
            if wait > 0:
                time.sleep(wait)
            self._last = time.time()

    def generate(self, system: str, user: str, schema: dict, schema_name: str = "output") -> Result:
        last = None
        for attempt in range(1, self.max_retries + 1):
            with self._sem:
                self._pace()
                t0 = time.time()
                try:
                    text, it, ot = self._call(system, user, schema, schema_name)
                    return Result(text, it, ot, round(time.time() - t0, 2), self.model, self.name, attempt)
                except Exception as e:                       # noqa: BLE001
                    if isinstance(e, AwaitingAgent):         # not an error: the scheme stays unfinished
                        raise
                    last = e
                    if not self._retryable(e) or attempt == self.max_retries:
                        break
            delay = min(120, 2 ** attempt) * (0.5 + random.random())
            time.sleep(delay)
        raise ProviderError(f"{self.name} failed after {attempt} attempts: {type(last).__name__}: {str(last)[:300]}")

    @staticmethod
    def _retryable(e) -> bool:
        s = f"{type(e).__name__} {e}".lower()
        return any(x in s for x in ("429", "rate", "timeout", "timed out", "overloaded", "500", "502", "503", "504",
                                    "connection", "temporarily", "unavailable"))

    def _call(self, system, user, schema, schema_name):        # -> (text, input_tokens, output_tokens)
        raise NotImplementedError


class OpenAICompatible(Provider):
    """OpenAI and NVIDIA NIM (OpenAI-compatible endpoint)."""
    name = "openai"
    base_url = None

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        from openai import OpenAI
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url, timeout=self.timeout, max_retries=0)

    def _call(self, system, user, schema, schema_name):
        kwargs = dict(model=self.model, messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                      max_tokens=self.max_out)
        strict = {"type": "json_schema", "json_schema": {"name": schema_name, "schema": schema, "strict": True}}
        if self.name == "openai":
            kwargs["response_format"] = strict
        else:
            # NVIDIA NIM accepts OpenAI-style json_schema (schema-guided decoding); fall back to json_object if refused
            kwargs["response_format"] = strict if not getattr(self, "_no_schema", False) else {"type": "json_object"}
            kwargs["temperature"] = 0
            # Nemotron reasons before answering; with reasoning on, long schemes used the whole output budget and
            # returned no JSON (pilot1). Off by default, as in YojanaMitra's own pipeline; LLM_NVIDIA_THINKING=1 keeps it.
            if os.getenv("LLM_NVIDIA_THINKING", "0") != "1":
                kwargs["extra_body"] = {"chat_template_kwargs": {"enable_thinking": False}}
        try:
            r = self.client.chat.completions.create(**kwargs)
        except Exception as e:                       # noqa: BLE001
            if self.name != "openai" and "400" in str(e) and kwargs["response_format"] is strict:
                self._no_schema = True
                kwargs["response_format"] = {"type": "json_object"}
                r = self.client.chat.completions.create(**kwargs)
            else:
                raise
        u = r.usage
        if r.choices[0].finish_reason == "length":
            raise Truncated(f"output cut off at max_tokens={self.max_out} (raise LLM_MAX_OUTPUT_TOKENS)")
        return r.choices[0].message.content or "", getattr(u, "prompt_tokens", 0) or 0, getattr(u, "completion_tokens", 0) or 0


class NvidiaProvider(OpenAICompatible):
    name = "nvidia"
    base_url = "https://integrate.api.nvidia.com/v1"


class AnthropicProvider(Provider):
    """Claude via the official SDK: streaming helper + structured output (output_config.format)."""
    name = "anthropic"

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        import anthropic
        self.client = anthropic.Anthropic(api_key=self.api_key, timeout=self.timeout, max_retries=0)
        self.effort = os.getenv("LLM_EFFORT", "high")

    def _call(self, system, user, schema, schema_name):
        with self.client.messages.stream(
                model=self.model, max_tokens=self.max_out, system=system,
                messages=[{"role": "user", "content": user}],
                output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": schema}}) as stream:
            msg = stream.get_final_message()
        if msg.stop_reason == "max_tokens":
            raise Truncated(f"output cut off at max_tokens={self.max_out} (raise LLM_MAX_OUTPUT_TOKENS)")
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        return text, msg.usage.input_tokens, msg.usage.output_tokens


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        from google import genai
        self.client = genai.Client(api_key=self.api_key)

    def _call(self, system, user, schema, schema_name):
        from google.genai import types
        r = self.client.models.generate_content(
            model=self.model, contents=user,
            config=types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json",
                                               max_output_tokens=self.max_out, temperature=0))
        um = r.usage_metadata
        return r.text or "", getattr(um, "prompt_token_count", 0) or 0, getattr(um, "candidates_token_count", 0) or 0


class AwaitingAgent(Exception):
    """The prompt was queued for an external agent; re-run the pipeline once the answer file exists."""


class AgentProvider(Provider):
    """File-queue provider: prompts go to <LLM_AGENT_DIR>/pending/<key>.json and answers are read from
    <LLM_AGENT_DIR>/responses/<key>.json. Used to run the pilot with Claude Code subagents (no API key).
    The key is a hash of purpose + system + prompt, so re-running the pipeline reproduces the same chain."""
    name = "agent"

    def __init__(self, model=None, api_key=None):           # noqa: D401  (no key needed)
        self.model = model or os.getenv("LLM_MODEL") or "claude-code-subagent"
        self.dir = os.getenv("LLM_AGENT_DIR")
        if not self.dir:
            raise ProviderError("set LLM_AGENT_DIR for the agent provider")
        for d in ("pending", "responses"):
            os.makedirs(os.path.join(self.dir, d), exist_ok=True)
        self.max_retries, self.min_interval, self.timeout, self.max_out = 1, 0.0, 0.0, 0
        self._sem = threading.BoundedSemaphore(64)
        self._lock, self._last = threading.Lock(), 0.0
        self._tl = threading.local()

    @property
    def current_sid(self):                                   # per thread, so parallel schemes label their prompts right
        return getattr(self._tl, "sid", None)

    @current_sid.setter
    def current_sid(self, v):
        self._tl.sid = v

    @staticmethod
    def key(purpose, system, user):
        import hashlib
        return hashlib.sha256(f"{purpose}\n{system}\n{user}".encode("utf-8")).hexdigest()[:20]

    def _call(self, system, user, schema, schema_name):
        k = self.key(schema_name, system, user)
        resp = os.path.join(self.dir, "responses", f"{k}.json")
        if os.path.exists(resp):
            text = open(resp, encoding="utf-8").read()
            return text, (len(system) + len(user)) // 4, len(text) // 4      # token counts are estimates (chars/4)
        with open(os.path.join(self.dir, "pending", f"{k}.json"), "w", encoding="utf-8") as fh:
            json.dump({"key": k, "scheme_id": self.current_sid, "purpose": schema_name, "system": system, "user": user,
                       "schema": schema}, fh, ensure_ascii=False)
        raise AwaitingAgent(f"awaiting agent response {k} ({schema_name})")


PROVIDERS = {"nvidia": NvidiaProvider, "anthropic": AnthropicProvider, "openai": OpenAICompatible, "gemini": GeminiProvider,
             "agent": AgentProvider}


def make(provider: str | None = None, model: str | None = None) -> Provider:
    p = (provider or os.getenv("LLM_PROVIDER") or "nvidia").lower()
    if p not in PROVIDERS:
        raise ProviderError(f"unknown provider {p!r}; choose one of {sorted(PROVIDERS)}")
    return PROVIDERS[p](model=model)


def parse_json(text: str):
    """Parse a model's JSON answer (tolerates code fences / leading prose)."""
    t = (text or "").strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1] if "\n" in t else t
        t = t.rsplit("```", 1)[0]
    try:
        return json.loads(t)
    except ValueError:
        a, b = t.find("{"), t.rfind("}")
        if a >= 0 and b > a:
            return json.loads(t[a:b + 1])
        raise
