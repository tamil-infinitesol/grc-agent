"""Thin wrapper around the Google Gen AI SDK (Gemini).

Everything else in the agent talks to the `LLM` protocol, so tests can swap in a fake model
and a different provider could be added later without touching the commands.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

Turn = tuple[str, str]  # (role, text) where role is "user" or "model"

RETRYABLE_CODES = {429, 500, 502, 503, 504}
OVERLOADED_CODES = {500, 502, 503, 504}  # try the next model instead of waiting long
MAX_ATTEMPTS = 5  # attempts per model; reduced to 2 when another model can take over


class LLMError(RuntimeError):
    """A model call failed in a way the user can act on. The message is safe to show as-is."""


def friendly_error(exc: Exception, model: str) -> LLMError:
    """Turn a Gemini SDK or network exception into a short, actionable message."""
    code = getattr(exc, "code", None)
    text = f"{getattr(exc, 'status', '') or ''} {getattr(exc, 'message', '') or exc}"
    if code in (401, 403) or "API_KEY" in text.upper() or "API key" in text:
        return LLMError("Gemini rejected the API key. Run `grc setup` to enter a valid key "
                        "(create one at https://aistudio.google.com/apikey).")
    if code == 404:
        return LLMError(f"The model '{model}' is not available for your API key. Set GEMINI_MODEL in "
                        "~/.grc-agent/.env to a model you can use (for example gemini-3.5-flash-lite).")
    if code == 429:
        return LLMError("Gemini rate limit or quota reached. Wait a minute and try again, or check your "
                        "quota at https://aistudio.google.com.")
    if code in OVERLOADED_CODES:
        return LLMError("Gemini is overloaded or unavailable right now. Try again in a minute.")
    if code == 400:
        return LLMError(f"Gemini rejected the request: {getattr(exc, 'message', None) or exc}")
    if code is None:
        return LLMError("Could not reach Gemini. Check your internet connection (and proxy settings) and try again.")
    return LLMError(f"Gemini error {code}: {getattr(exc, 'message', None) or exc}")


class LLM(Protocol):
    def generate(self, prompt: str, system: str) -> str: ...

    def generate_structured(self, prompt: str, system: str, schema: type[T]) -> T: ...

    def chat(self, history: Sequence[Turn], system: str) -> str: ...


class GeminiLLM:
    """Gemini implementation of the LLM protocol using the `google-genai` SDK."""

    def __init__(
        self,
        api_key: str,
        model: str,
        temperature: float = 0.3,
        fallback_models: Sequence[str] = (),
        on_fallback: Callable[[str, str], None] | None = None,
        client=None,
        retry_delay: float = 2.0,
    ):
        if client is None:
            from google import genai  # imported lazily so tests don't need network or credentials

            client = genai.Client(api_key=api_key)
        self._client = client
        self.model = model
        self.temperature = temperature
        self.fallback_models = [m for m in dict.fromkeys(fallback_models) if m and m != model]
        self.on_fallback = on_fallback
        self.retry_delay = retry_delay

    # -- internals -----------------------------------------------------------------------------
    def _config(self, system: str, schema: type[BaseModel] | None = None):
        from google.genai import types

        kwargs = {"system_instruction": system, "temperature": self.temperature}
        if schema is not None:
            kwargs["response_mime_type"] = "application/json"
            kwargs["response_schema"] = schema
        return types.GenerateContentConfig(**kwargs)

    def _try_model(self, model: str, contents, config, attempts: int):
        """Call one model, retrying rate limits, overloads and network drops with backoff."""
        delay = self.retry_delay
        for attempt in range(1, attempts + 1):
            try:
                return self._client.models.generate_content(model=model, contents=contents, config=config)
            except Exception as exc:
                code = getattr(exc, "code", None)
                transient = code in RETRYABLE_CODES or (code is None and _is_network_error(exc))
                if not transient or attempt == attempts:
                    raise
                time.sleep(delay)
                delay *= 2
        raise RuntimeError("unreachable")

    def _call(self, contents, config):
        """Use the configured model; if it is retired (404) or overloaded, move on to the fallbacks.

        Once a fallback works it becomes the model for the rest of the session.
        """
        candidates = [self.model, *[m for m in self.fallback_models if m != self.model]]
        last_exc: Exception | None = None
        for i, model in enumerate(candidates):
            has_next = i < len(candidates) - 1
            try:
                resp = self._try_model(model, contents, config, attempts=2 if has_next else MAX_ATTEMPTS)
            except Exception as exc:
                code = getattr(exc, "code", None)
                if not _is_api_or_network_error(exc):
                    raise
                last_exc = exc
                if has_next and (code == 404 or code in OVERLOADED_CODES):
                    continue
                raise friendly_error(exc, model) from exc
            if model != self.model:
                previous, self.model = self.model, model
                if self.on_fallback:
                    self.on_fallback(previous, model)
            return resp
        raise friendly_error(last_exc or RuntimeError("no model available"), self.model)

    # -- public API ----------------------------------------------------------------------------
    def generate(self, prompt: str, system: str) -> str:
        resp = self._call(prompt, self._config(system))
        return (resp.text or "").strip()

    def generate_structured(self, prompt: str, system: str, schema: type[T]) -> T:
        resp = self._call(prompt, self._config(system, schema))
        parsed = getattr(resp, "parsed", None)
        if isinstance(parsed, schema):
            return parsed
        return schema.model_validate_json(resp.text or "{}")

    def chat(self, history: Sequence[Turn], system: str) -> str:
        from google.genai import types

        contents = [
            types.Content(role=role, parts=[types.Part(text=text)]) for role, text in history
        ]
        resp = self._call(contents, self._config(system))
        return (resp.text or "").strip()


def _network_error_types() -> tuple[type[BaseException], ...]:
    """Connection/timeout exception types from whichever HTTP stack google-genai uses (it has changed)."""
    types_: list[type[BaseException]] = [ConnectionError, TimeoutError]
    for module, name in (("httpx2", "TransportError"), ("httpx", "TransportError"),
                         ("requests", "ConnectionError"), ("requests", "Timeout")):
        try:
            types_.append(getattr(__import__(module), name))
        except (ImportError, AttributeError):
            continue
    return tuple(types_)


def _is_network_error(exc: Exception) -> bool:
    return isinstance(exc, _network_error_types())


def _is_api_or_network_error(exc: Exception) -> bool:
    try:
        from google.genai import errors
    except ImportError:  # pragma: no cover
        return _is_network_error(exc)
    return isinstance(exc, errors.APIError) or _is_network_error(exc)
