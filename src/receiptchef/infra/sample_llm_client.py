"""(Could) SampleLLMClient (C-28; FR-10.5, D-14, S-D1 to S-D3).

Answers from recorded JSON keyed by schema class name, validated into the schema passed at
call time, so this module never imports the service layer. Never imports `anthropic`.
"""

from __future__ import annotations

from typing import Any, Literal, TypeVar

from pydantic import BaseModel, ValidationError

from receiptchef.domain.models import FrozenModel, PreparedImage, PromptParts
from receiptchef.domain.results import LLMResponse

M = TypeVar("M", bound=BaseModel)


class SampleResponses(FrozenModel):
    format_version: Literal[1]
    description: str
    responses: dict[str, dict[str, Any]]


class SampleLLMClient:
    """Implements `LLMClient` without network access (PS-1, PS-3)."""

    def __init__(self, recorded: SampleResponses) -> None:
        self._recorded = recorded
        self.calls = 0

    def _answer(self, schema: type[M]) -> LLMResponse[M]:
        raw = self._recorded.responses.get(schema.__name__)
        if raw is None:  # BR-S7: nothing recorded for this request
            return LLMResponse[M].unavailable("sample_mode")
        self.calls += 1
        try:
            value = schema.model_validate(raw)
        except ValidationError:
            return LLMResponse[M].invalid("validation")
        return LLMResponse[M].ok(value)

    def vision_json(
        self, prompt: PromptParts, image: PreparedImage, schema: type[M]
    ) -> LLMResponse[M]:
        return self._answer(schema)

    def text_json(self, prompt: PromptParts, schema: type[M]) -> LLMResponse[M]:
        return self._answer(schema)
