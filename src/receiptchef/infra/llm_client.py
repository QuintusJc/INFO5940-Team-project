"""The only module that calls the Anthropic API (C-22, NFR-1.4).

Design: nfr-design-patterns.md P-1 to P-4; business-rules.md BR-L1 to BR-L6.
"""

from __future__ import annotations

import base64
import time
from typing import Protocol, TypeVar

import anthropic
import httpx
from anthropic.types import AnthropicBetaParam
from anthropic.types.beta import BetaContentBlockParam, BetaMessageParam, BetaOutputConfigParam
from pydantic import BaseModel, ValidationError

from receiptchef.domain.models import ErrorKind, PreparedImage, PromptParts
from receiptchef.domain.results import LLMResponse
from receiptchef.infra.config import Effort
from receiptchef.infra.logging_setup import log_event

M = TypeVar("M", bound=BaseModel)

MAX_OUTPUT_TOKENS = 4000  # NFR-3.2
MAX_RETRIES = 1  # FR-10.1: one automatic retry, done by the SDK (P-2)
REQUEST_TIMEOUT = httpx.Timeout(90.0, connect=10.0)  # NR-5
BETAS: list[AnthropicBetaParam] = [
    "structured-outputs-2025-12-15",
    "server-side-fallback-2026-07-01",  # Q1 A: server-side refusal fallback
]


class LLMClient(Protocol):
    def vision_json(
        self, prompt: PromptParts, image: PreparedImage, schema: type[M]
    ) -> LLMResponse[M]: ...

    def text_json(self, prompt: PromptParts, schema: type[M]) -> LLMResponse[M]: ...


def error_kind_for(exc: Exception) -> ErrorKind:
    """Map an SDK exception to a fixed kind, most specific first (P-3)."""
    if isinstance(exc, anthropic.APITimeoutError):
        return "timeout"
    if isinstance(exc, anthropic.APIConnectionError):
        return "network"
    if isinstance(exc, anthropic.RateLimitError):
        return "rate_limit"
    if isinstance(exc, anthropic.AuthenticationError | anthropic.PermissionDeniedError):
        return "auth"
    if isinstance(exc, anthropic.APIStatusError):
        return "server" if exc.status_code >= 500 else "api_error"
    return "api_error"


def build_messages(prompt: PromptParts, image: PreparedImage | None) -> list[BetaMessageParam]:
    """Prompt messages as API dicts; the image goes before the last user message's text."""
    contents: list[list[BetaContentBlockParam]] = [
        [{"type": "text", "text": m.text}] for m in prompt.messages
    ]
    if image is not None:
        contents[-1].insert(
            0,
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": image.media_type,
                    "data": base64.standard_b64encode(image.data).decode("ascii"),
                },
            },
        )
    return [
        {"role": m.role, "content": content}
        for m, content in zip(prompt.messages, contents, strict=True)
    ]


class AnthropicLLMClient:
    """Implements LLMClient with the Anthropic Python SDK."""

    def __init__(
        self,
        api_key: str,
        model: str,
        effort: Effort = "low",
        max_output_tokens: int = MAX_OUTPUT_TOKENS,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._model = model
        self._effort = effort
        self._max_tokens = max_output_tokens
        self._client = anthropic.Anthropic(
            api_key=api_key,
            max_retries=MAX_RETRIES,
            timeout=REQUEST_TIMEOUT,
            http_client=http_client,
        )

    def vision_json(
        self, prompt: PromptParts, image: PreparedImage, schema: type[M]
    ) -> LLMResponse[M]:
        return self._call("vision_json", prompt, image, schema)

    def text_json(self, prompt: PromptParts, schema: type[M]) -> LLMResponse[M]:
        return self._call("text_json", prompt, None, schema)

    def _call(
        self, step: str, prompt: PromptParts, image: PreparedImage | None, schema: type[M]
    ) -> LLMResponse[M]:
        started = time.monotonic()
        result = self._request(prompt, image, schema)
        log_event(
            "llm",
            step,
            int((time.monotonic() - started) * 1000),
            error_kind=result.error_kind,
        )
        return result

    def _request(
        self, prompt: PromptParts, image: PreparedImage | None, schema: type[M]
    ) -> LLMResponse[M]:
        output_config: BetaOutputConfigParam = {
            "format": {"type": "json_schema", "schema": anthropic.transform_schema(schema)},
            "effort": self._effort,
        }
        try:
            response = self._client.beta.messages.create(
                model=self._model,
                max_tokens=self._max_tokens,
                system=prompt.system,
                messages=build_messages(prompt, image),
                output_config=output_config,
                betas=BETAS,
                fallbacks="default",
            )
        except anthropic.APIError as exc:
            return LLMResponse[M].unavailable(error_kind_for(exc))

        # Check why the model stopped before reading the text (BR-L3, U1-D21).
        if response.stop_reason == "refusal":
            return LLMResponse[M].invalid("refusal")
        if response.stop_reason == "max_tokens":
            return LLMResponse[M].invalid("max_tokens")
        text = "".join(block.text for block in response.content if block.type == "text")
        if not text.strip():
            return LLMResponse[M].invalid("validation")
        try:
            value = schema.model_validate_json(text)
        except ValidationError:
            return LLMResponse[M].invalid("validation")
        return LLMResponse[M].ok(value)
