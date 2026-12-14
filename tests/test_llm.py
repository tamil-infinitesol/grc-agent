"""GeminiLLM retry, model fallback and error messages, using a fake client (no network)."""

from __future__ import annotations

import pytest
from google.genai import errors

from grc_agent.llm import GeminiLLM, LLMError


def api_error(code: int, message: str = "boom", status: str = "") -> errors.APIError:
    cls = errors.ClientError if code < 500 else errors.ServerError
    return cls(code, {"error": {"code": code, "message": message, "status": status}})


class Resp:
    def __init__(self, text: str):
        self.text = text


class FakeClient:
    """Each model maps to a list of outcomes (an exception to raise, or reply text), consumed in order."""

    def __init__(self, script: dict[str, list]):
        self.script = script
        self.calls: list[str] = []
        self.models = self

    def generate_content(self, model, contents, config):
        self.calls.append(model)
        outcomes = self.script.get(model) or [api_error(404, f"models/{model} not found")]
        outcome = outcomes.pop(0) if len(outcomes) > 1 else outcomes[0]
        if isinstance(outcome, Exception):
            raise outcome
        return Resp(outcome)


def make(script, model="primary", fallbacks=("backup",), notices=None):
    return GeminiLLM(api_key="k", model=model, fallback_models=fallbacks, client=FakeClient(script),
                     retry_delay=0, on_fallback=(lambda o, n: notices.append((o, n))) if notices is not None else None)


def test_uses_primary_model_when_it_works():
    llm = make({"primary": ["hello"]})
    assert llm.generate("p", "s") == "hello"
    assert llm._client.calls == ["primary"]


def test_retired_model_falls_back_and_sticks():
    notices = []
    llm = make({"primary": [api_error(404, "no longer available")], "backup": ["from backup"]}, notices=notices)
    assert llm.generate("p", "s") == "from backup"
    assert notices == [("primary", "backup")]
    assert llm.model == "backup"
    llm.generate("p", "s")
    assert llm._client.calls == ["primary", "backup", "backup"]  # no second try of the retired model


def test_overloaded_model_retries_briefly_then_falls_back():
    llm = make({"primary": [api_error(503, "high demand")], "backup": ["ok"]})
    assert llm.generate("p", "s") == "ok"
    assert llm._client.calls == ["primary", "primary", "backup"]


def test_transient_error_recovers_on_retry():
    llm = make({"primary": [api_error(503), "second time lucky"]})
    assert llm.generate("p", "s") == "second time lucky"


def test_bad_key_is_not_retried_and_gives_setup_hint():
    llm = make({"primary": [api_error(400, "API key not valid", "INVALID_ARGUMENT")]})
    with pytest.raises(LLMError, match="grc setup"):
        llm.generate("p", "s")
    assert llm._client.calls == ["primary"]


def test_all_models_retired_names_the_setting():
    llm = make({}, fallbacks=("backup",))
    with pytest.raises(LLMError, match="GEMINI_MODEL"):
        llm.generate("p", "s")


def test_everything_overloaded_says_try_again():
    llm = make({"primary": [api_error(503)], "backup": [api_error(503)]})
    with pytest.raises(LLMError, match="overloaded"):
        llm.generate("p", "s")


@pytest.mark.parametrize("module", ["builtins", "httpx2", "httpx"])
def test_network_failure_gives_connection_hint(module):
    if module == "builtins":
        exc = ConnectionError("dns")
    else:
        exc = pytest.importorskip(module).ConnectError("dns")
    llm = make({"primary": [exc]}, fallbacks=())
    with pytest.raises(LLMError, match="internet connection"):
        llm.generate("p", "s")
    assert llm._client.calls == ["primary"] * 5  # retried with backoff first


def test_rate_limit_message():
    llm = make({"primary": [api_error(429, "quota")]}, fallbacks=())
    with pytest.raises(LLMError, match="rate limit"):
        llm.generate("p", "s")


def test_unrelated_exceptions_are_not_swallowed():
    llm = make({"primary": [ValueError("bug")]})
    with pytest.raises(ValueError):
        llm.generate("p", "s")
