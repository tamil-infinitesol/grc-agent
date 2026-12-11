"""Thin wrapper around the Google Gen AI SDK (Gemini).

Everything else in the agent talks to the `LLM` protocol, so tests can swap in a fake model
and a different provider could be added later without touching the commands.
"""

from __future__ import annotations

import time
from collections.abc import Sequence
from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

Turn = tuple[str, str]  # (role, text) where role is "user" or "model"

RETRYABLE_CODES = {429, 500, 502, 503, 504}


class LLM(Protocol):
    def generate(self, prompt: str, system: str) -> str: ...

    def generate_structured(self, prompt: str, system: str, schema: type[T]) -> T: ...

    def chat(self, history: Sequence[Turn], system: str) -> str: ...


class GeminiLLM:
    """Gemini implementation of the LLM protocol using the `google-genai` SDK."""

    def __init__(self, api_key: str, model: str, temperature: float = 0.3, max_retries: int = 4):
        from google import genai  # imported lazily so tests don't need network or credentials

        self._client = genai.Client(api_key=api_key)
        self.model = model
        self.temperature = temperature
        self.max_retries = max_retries

    # -- internals -----------------------------------------------------------------------------
    def _config(self, system: str, schema: type[BaseModel] | None = None):
        from google.genai import types

        kwargs = {"system_instruction": system, "temperature": self.temperature}
        if schema is not None:
            kwargs["response_mime_type"] = "application/json"
            kwargs["response_schema"] = schema
        return types.GenerateContentConfig(**kwargs)

    def _call(self, contents, config):
        from google.genai import errors

        delay = 2.0
        for attempt in range(self.max_retries + 1):
            try:
                return self._client.models.generate_content(
                    model=self.model, contents=contents, config=config
                )
            except errors.APIError as exc:  # rate limits and transient server errors
                code = getattr(exc, "code", None)
                if code not in RETRYABLE_CODES or attempt == self.max_retries:
                    raise
                time.sleep(delay)
                delay *= 2
        raise RuntimeError("unreachable")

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
