"""Pluggable LLM providers. No AWS, no boto3.

Provider is chosen by env var LLM_PROVIDER, or auto-detected from the first API key present.

  LLM_PROVIDER     openai | anthropic | gemini | openrouter | ollama
  LLM_MODEL        the model that plays the help desk agent (default gemini-3.8-flash)
  LLM_JUDGE_MODEL  the model that grades it (falls back to LLM_MODEL)

Every provider exposes one small interface, so the harness never depends on a single vendor:

    complete(prompt, system=None, max_tokens=..., temperature=..., json_mode=False) -> LLMResponse

Prices are USD per 1M tokens and are used only for the budget ceiling and cost reporting.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass

import httpx

DEFAULT_TIMEOUT = 120.0

# USD per 1M tokens: (input, output). Longest matching prefix wins.
_PRICES_PER_MILLION = {
    "gemini-3.8-flash": (0.75, 3.75),
    "gemini-3.8-flash-lite": (0.15, 0.60),
    "gemini-3.6-flash": (0.75, 3.75),
    "gemini-3.5-flash": (0.30, 2.50),
    "gemini-3-flash": (0.30, 2.50),
    "gemini-3-pro": (2.00, 12.00),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-pro": (1.25, 10.00),
    "gemini-2.0-flash": (0.10, 0.40),
    "gpt-4.1": (2.00, 8.00),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4o": (2.50, 10.00),
    "o3": (2.00, 8.00),
    "o4-mini": (1.10, 4.40),
    "claude-opus-4": (15.00, 75.00),
    "claude-sonnet-4": (3.00, 15.00),
    "claude-3-5-haiku": (0.80, 4.00),
}
_UNKNOWN_PRICE = (1.00, 5.00)

DEFAULT_MODEL = "gemini-3.8-flash"


def price_per_million(model: str) -> tuple[float, float]:
    for prefix, price in sorted(_PRICES_PER_MILLION.items(), key=lambda kv: -len(kv[0])):
        if model.startswith(prefix):
            return price
    return _UNKNOWN_PRICE


def cost_usd(model: str, in_tokens: int, out_tokens: int) -> float:
    pin, pout = price_per_million(model)
    return (in_tokens / 1_000_000) * pin + (out_tokens / 1_000_000) * pout


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    in_tokens: int
    out_tokens: int

    @property
    def cost_usd(self) -> float:
        return cost_usd(self.model, self.in_tokens, self.out_tokens)


class ProviderError(RuntimeError):
    pass


class LLMProvider:
    name = "base"
    supports_json_mode = False

    def complete(self, prompt, system=None, max_tokens=1024, temperature=0.0, json_mode=False):
        """Call the provider, retrying transient failures.

        A truncated or malformed reply is usually a transient capacity or truncation issue, so
        retry a couple of times before giving up. The caller's budget still applies, because
        spend is charged per attempt.
        """
        attempts = int(os.environ.get("LLM_MAX_ATTEMPTS", "3"))
        last: Exception | None = None
        for attempt in range(attempts):
            try:
                return self._call(prompt, system, max_tokens, temperature, json_mode)
            except (httpx.HTTPError, ProviderError, KeyError, IndexError) as exc:
                last = exc
                if attempt + 1 < attempts:
                    time.sleep(min(2**attempt, 8))
        raise ProviderError(f"{self.name} failed after {attempts} attempts: {last}") from last

    def _call(self, prompt, system, max_tokens, temperature, json_mode) -> LLMResponse:
        raise NotImplementedError


class OpenAIProvider(LLMProvider):
    name = "openai"
    supports_json_mode = True

    def __init__(self, api_key=None, base_url="https://api.openai.com/v1") -> None:
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.base_url = base_url.rstrip("/")
        if not self.api_key:
            raise ProviderError("OPENAI_API_KEY is not set")

    def _call(self, prompt, system, max_tokens, temperature, json_mode):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": os.environ.get("LLM_MODEL", DEFAULT_MODEL),
            "messages": messages,
            "max_completion_tokens": max_tokens,
            "temperature": temperature,
        }
        if json_mode and self.supports_json_mode:
            payload["response_format"] = {"type": "json_object"}
        with httpx.Client(timeout=DEFAULT_TIMEOUT) as client:
            resp = client.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
        usage = data.get("usage", {})
        return LLMResponse(
            text=data["choices"][0]["message"]["content"],
            model=data.get("model", payload["model"]),
            in_tokens=usage.get("prompt_tokens", 0),
            out_tokens=usage.get("completion_tokens", 0),
        )


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, api_key=None) -> None:
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        if not self.api_key:
            raise ProviderError("ANTHROPIC_API_KEY is not set")

    def _call(self, prompt, system, max_tokens, temperature, json_mode):
        if json_mode:
            prompt = f"{prompt}\n\nRespond with a single JSON object and nothing else."
        payload = {
            "model": os.environ.get("LLM_MODEL", DEFAULT_MODEL),
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            payload["system"] = system
        with httpx.Client(timeout=DEFAULT_TIMEOUT) as client:
            resp = client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                },
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
        usage = data.get("usage", {})
        text = "".join(
            b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"
        )
        return LLMResponse(
            text=text,
            model=data.get("model", payload["model"]),
            in_tokens=usage.get("input_tokens", 0),
            out_tokens=usage.get("output_tokens", 0),
        )


class GeminiProvider(LLMProvider):
    name = "gemini"
    supports_json_mode = True

    def __init__(self, api_key=None) -> None:
        self.api_key = api_key or os.environ.get("GEMINI_API_KEY", "")
        if not self.api_key:
            raise ProviderError("GEMINI_API_KEY is not set")

    def _call(self, prompt, system, max_tokens, temperature, json_mode):
        model = os.environ.get("LLM_MODEL", DEFAULT_MODEL)
        thinking_budget = int(os.environ.get("GEMINI_THINKING_BUDGET", "0"))
        # Leave headroom for the reply: Gemini truncates at maxOutputTokens, and a truncated
        # JSON object is unusable.
        output_budget = max_tokens + int(os.environ.get("GEMINI_OUTPUT_HEADROOM", "2048"))
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": output_budget,
                "temperature": temperature,
                # Gemini 3.x spends output tokens on thinking by default, which truncates
                # short JSON replies. Budget 0 turns thinking off for structured output.
                "thinkingConfig": {"thinkingBudget": thinking_budget},
            },
        }
        if json_mode:
            payload["generationConfig"]["responseMimeType"] = "application/json"
        if system:
            payload["systemInstruction"] = {"parts": [{"text": system}]}
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        with httpx.Client(timeout=DEFAULT_TIMEOUT) as client:
            resp = client.post(url, params={"key": self.api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()
        usage = data.get("usageMetadata", {})
        candidates = data.get("candidates") or [{}]
        parts = candidates[0].get("content", {}).get("parts", [{}])
        text = "".join(p.get("text", "") for p in parts)
        return LLMResponse(
            text=text,
            model=model,
            in_tokens=usage.get("promptTokenCount", 0),
            out_tokens=usage.get("candidatesTokenCount", 0),
        )


class OpenRouterProvider(OpenAIProvider):
    name = "openrouter"

    def __init__(self, api_key=None) -> None:
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY", "")
        self.base_url = "https://openrouter.ai/api/v1"
        if not self.api_key:
            raise ProviderError("OPENROUTER_API_KEY is not set")


class OllamaProvider(LLMProvider):
    """Local model. No API key, no cost, no network beyond localhost."""

    name = "ollama"
    supports_json_mode = True

    def __init__(self, base_url=None) -> None:
        self.base_url = (
            base_url or os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        ).rstrip("/")

    def _call(self, prompt, system, max_tokens, temperature, json_mode):
        model = os.environ.get("LLM_MODEL", "llama3.1")
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if json_mode:
            payload["format"] = "json"
        with httpx.Client(timeout=DEFAULT_TIMEOUT) as client:
            resp = client.post(f"{self.base_url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
        return LLMResponse(
            text=data.get("message", {}).get("content", ""),
            model=model,
            in_tokens=data.get("prompt_eval_count", 0),
            out_tokens=data.get("eval_count", 0),
        )


_PROVIDERS = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
    "openrouter": OpenRouterProvider,
    "ollama": OllamaProvider,
}

_AUTO_KEYS = (
    ("gemini", "GEMINI_API_KEY"),
    ("openai", "OPENAI_API_KEY"),
    ("anthropic", "ANTHROPIC_API_KEY"),
    ("openrouter", "OPENROUTER_API_KEY"),
)


def build_provider(name: str | None = None) -> LLMProvider:
    """Build a provider from a name, or auto-detect from the first key present."""
    name = (name or os.environ.get("LLM_PROVIDER") or "").strip().lower()
    if name:
        if name not in _PROVIDERS:
            raise ProviderError(f"unknown provider {name!r}; known: {sorted(_PROVIDERS)}")
        return _PROVIDERS[name]()

    for candidate, key_env in _AUTO_KEYS:
        if os.environ.get(key_env):
            return _PROVIDERS[candidate]()
    raise ProviderError(
        "no provider found: set LLM_PROVIDER, or an API key "
        f"(one of {', '.join(k for _, k in _AUTO_KEYS)})"
    )


def extract_json(text: str) -> dict:
    """Parse a JSON object from a model reply, tolerating code fences and prose."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        parts = cleaned.split("```")
        cleaned = parts[1] if len(parts) > 1 else cleaned
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip("```").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start == -1 or end == -1:
            raise ProviderError(f"model reply was not JSON: {text[:200]!r}")
        return json.loads(cleaned[start : end + 1])

