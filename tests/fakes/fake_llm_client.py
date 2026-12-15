"""FakeLLMClient (T-01): recorded responses, no network (NFR-5.3). Test-only."""

from __future__ import annotations

from typing import TypeVar

from pydantic import BaseModel

from receiptchef.domain.models import PreparedImage, PromptParts
from receiptchef.domain.results import LLMResponse

M = TypeVar("M", bound=BaseModel)

Recorded = BaseModel | LLMResponse[BaseModel]


class FakeLLMClient:
    """Returns `responses` in order. A model instance becomes an `ok` response; an
    `LLMResponse` is returned as given. `calls` records "vision:Schema" / "text:Schema"."""

    def __init__(self, responses: list[Recorded]) -> None:
        self._responses = list(responses)
        self.calls: list[str] = []
        self.prompts: list[PromptParts] = []
        self.images: list[PreparedImage] = []

    def vision_json(
        self, prompt: PromptParts, image: PreparedImage, schema: type[M]
    ) -> LLMResponse[M]:
        self.images.append(image)
        return self._next("vision", prompt, schema)

    def text_json(self, prompt: PromptParts, schema: type[M]) -> LLMResponse[M]:
        return self._next("text", prompt, schema)

    def _next(self, kind: str, prompt: PromptParts, schema: type[M]) -> LLMResponse[M]:
        self.calls.append(f"{kind}:{schema.__name__}")
        self.prompts.append(prompt)
        if not self._responses:
            raise AssertionError(f"FakeLLMClient has no response left for {kind}:{schema.__name__}")
        recorded = self._responses.pop(0)
        if isinstance(recorded, LLMResponse):
            if recorded.value is not None and not isinstance(recorded.value, schema):
                raise AssertionError(f"recorded value is not a {schema.__name__}")
            return recorded  # type: ignore[return-value]
        if not isinstance(recorded, schema):
            raise AssertionError(f"recorded {type(recorded).__name__}, expected {schema.__name__}")
        return LLMResponse[M].ok(recorded)
