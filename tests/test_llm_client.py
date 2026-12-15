"""AnthropicLLMClient against a fake HTTP transport (NR-2, NR-3, NR-9, TP-5; US-ERR-01 Scenario 2).

The real SDK runs; only the network is replaced by httpx.MockTransport.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import BaseModel

from receiptchef.domain.models import PreparedImage, PromptMessage, PromptParts
from receiptchef.infra.llm_client import AnthropicLLMClient
from receiptchef.infra.logging_setup import LOGGER_NAME, configure_logging

SECRET_PROMPT = "RECEIPT LINE 2LB PEANUT BUTTER"
PROMPT = PromptParts(
    system="Return JSON only.", messages=[PromptMessage(role="user", text=SECRET_PROMPT)]
)
IMAGE = PreparedImage(data=b"\xff\xd8fake-jpeg", media_type="image/jpeg")


class Dish(BaseModel):
    name: str
    minutes: int


Handler = Callable[[httpx.Request], httpx.Response]


def message(text: str, stop_reason: str = "end_turn") -> dict[str, Any]:
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-5-5",
        "content": [{"type": "text", "text": text}] if text else [],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 10, "output_tokens": 5},
    }


def ok_response(
    text: str = '{"name": "Stir-fry", "minutes": 20}', stop: str = "end_turn"
) -> httpx.Response:
    return httpx.Response(200, json=message(text, stop))


def error_response(status: int, body_text: str = "error") -> httpx.Response:
    return httpx.Response(
        status,
        json={"type": "error", "error": {"type": "api_error", "message": body_text}},
        headers={"retry-after-ms": "1"},
    )


class Recorder:
    """Plays back handlers in order and records each request."""

    def __init__(self, *handlers: Handler | httpx.Response) -> None:
        self.handlers = list(handlers)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        handler = self.handlers.pop(0) if len(self.handlers) > 1 else self.handlers[0]
        return handler(request) if callable(handler) else handler

    def body(self, index: int = -1) -> dict[str, Any]:
        return json.loads(self.requests[index].content)


def client_for(recorder: Recorder, effort: str = "low") -> AnthropicLLMClient:
    return AnthropicLLMClient(
        api_key="sk-test-key",
        model="claude-sonnet-5-5",
        effort=effort,  # type: ignore[arg-type]
        http_client=httpx.Client(transport=httpx.MockTransport(recorder)),
    )


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("anthropic._base_client.time.sleep", lambda _seconds: None)


def raise_(exc: Exception) -> Handler:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise exc

    return handler


def test_success_returns_validated_value() -> None:
    recorder = Recorder(ok_response())
    result = client_for(recorder).text_json(PROMPT, Dish)
    assert result.status == "ok"
    assert result.value == Dish(name="Stir-fry", minutes=20)
    assert len(recorder.requests) == 1


def test_request_shape() -> None:
    recorder = Recorder(ok_response())
    client_for(recorder, effort="medium").text_json(PROMPT, Dish)
    body = recorder.body()
    assert body["model"] == "claude-sonnet-5-5"
    assert body["max_tokens"] == 4000  # NR-3
    assert body["system"] == "Return JSON only."
    assert body["output_config"]["effort"] == "medium"
    assert body["output_config"]["format"]["type"] == "json_schema"
    assert set(body["output_config"]["format"]["schema"]["properties"]) == {"name", "minutes"}
    assert body["fallbacks"] == "default"  # Q1 A
    beta_header = recorder.requests[-1].headers["anthropic-beta"]
    assert "server-side-fallback-2026-07-01" in beta_header
    assert body["messages"] == [
        {"role": "user", "content": [{"type": "text", "text": SECRET_PROMPT}]}
    ]


def test_vision_request_puts_image_before_text() -> None:
    recorder = Recorder(ok_response())
    client_for(recorder).vision_json(PROMPT, IMAGE, Dish)
    content = recorder.body()["messages"][-1]["content"]
    assert [block["type"] for block in content] == ["image", "text"]
    assert content[0]["source"]["media_type"] == "image/jpeg"


def test_server_error_then_success_retries_once() -> None:
    recorder = Recorder(error_response(503), ok_response())
    result = client_for(recorder).text_json(PROMPT, Dish)
    assert result.status == "ok"
    assert len(recorder.requests) == 2


@pytest.mark.parametrize(
    ("status", "kind", "attempts"),
    [
        (503, "server", 2),
        (500, "server", 2),
        (429, "rate_limit", 2),
        (401, "auth", 1),
        (403, "auth", 1),
        (400, "api_error", 1),
        (404, "api_error", 1),
    ],
)
def test_status_errors(status: int, kind: str, attempts: int) -> None:
    recorder = Recorder(error_response(status))
    result = client_for(recorder).text_json(PROMPT, Dish)
    assert (result.status, result.error_kind, result.value) == ("unavailable", kind, None)
    assert len(recorder.requests) == attempts  # BR-L2, BR-L5


@pytest.mark.parametrize(
    ("exc", "kind"),
    [
        (httpx.ConnectTimeout("slow"), "timeout"),
        (httpx.ReadTimeout("slow"), "timeout"),
        (httpx.ConnectError("down"), "network"),
    ],
)
def test_transport_errors_retry_once(exc: Exception, kind: str) -> None:
    recorder = Recorder(raise_(exc))
    result = client_for(recorder).text_json(PROMPT, Dish)
    assert (result.status, result.error_kind) == ("unavailable", kind)
    assert len(recorder.requests) == 2


@pytest.mark.parametrize(
    ("response", "kind"),
    [
        (ok_response('{"name": "x"'), "validation"),
        (ok_response('{"name": "x", "minutes": "soon"}'), "validation"),
        (ok_response(""), "validation"),
        (ok_response('{"name": "x", "min', stop="max_tokens"), "max_tokens"),
        (ok_response("I can't help with that.", stop="refusal"), "refusal"),
    ],
)
def test_invalid_output(response: httpx.Response, kind: str) -> None:
    recorder = Recorder(response)
    result = client_for(recorder).text_json(PROMPT, Dish)
    assert (result.status, result.error_kind, result.value) == ("invalid_output", kind, None)
    assert len(recorder.requests) == 1  # validation is not retried by the client


_secret_text = st.text(min_size=1, max_size=40).map(lambda s: f"SECRET::{s}")


@given(
    st.one_of(
        st.tuples(
            st.just("status"), st.sampled_from([400, 401, 403, 404, 429, 500, 503]), _secret_text
        ),
        st.tuples(st.just("connect"), st.just(0), _secret_text),
        st.tuples(st.just("timeout"), st.just(0), _secret_text),
    )
)
def test_failures_never_leak_message_text(case: tuple[str, int, str]) -> None:
    """TP-5: unavailable, fixed kind, and no exception or body text in the result."""
    kind, status, text = case
    if kind == "status":
        recorder = Recorder(error_response(status, text))
    elif kind == "connect":
        recorder = Recorder(raise_(httpx.ConnectError(text)))
    else:
        recorder = Recorder(raise_(httpx.ReadTimeout(text)))
    result = client_for(recorder).text_json(PROMPT, Dish)
    assert result.status == "unavailable" and result.value is None
    dumped = result.model_dump_json()
    assert "SECRET::" not in dumped


def test_log_line_has_no_prompt_or_key(caplog: pytest.LogCaptureFixture) -> None:
    configure_logging()
    logging.getLogger(LOGGER_NAME).propagate = True
    caplog.set_level(logging.DEBUG)
    client_for(Recorder(error_response(503, SECRET_PROMPT))).text_json(PROMPT, Dish)
    text = caplog.text
    assert "stage=llm step=text_json" in text and "error_kind=server" in text
    assert SECRET_PROMPT not in text  # U1-D23: SDK debug logging is capped
    assert "sk-test-key" not in text
