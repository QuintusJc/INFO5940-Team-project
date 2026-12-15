"""FakeLLMClient behaviour (T-01) and protocol conformance."""

from __future__ import annotations

import pytest

from receiptchef.domain.models import (
    DietaryPreferences,
    PreparedImage,
    PromptMessage,
    PromptParts,
    RecipePreferences,
)
from receiptchef.domain.results import LLMResponse
from receiptchef.infra.llm_client import LLMClient
from tests.fakes.fake_llm_client import FakeLLMClient

PROMPT = PromptParts(system="s", messages=[PromptMessage(role="user", text="u")])
IMAGE = PreparedImage(data=b"x", media_type="image/png")


def test_returns_in_order_and_records_calls() -> None:
    prefs = DietaryPreferences(onboarding_state="none")
    fake = FakeLLMClient([prefs, LLMResponse[DietaryPreferences].unavailable("timeout")])
    client: LLMClient = fake
    first = client.vision_json(PROMPT, IMAGE, DietaryPreferences)
    second = client.text_json(PROMPT, DietaryPreferences)
    assert first.status == "ok" and first.value == prefs
    assert second.status == "unavailable" and second.error_kind == "timeout"
    assert fake.calls == ["vision:DietaryPreferences", "text:DietaryPreferences"]
    assert fake.images == [IMAGE]


def test_wrong_schema_or_exhausted_fails_loudly() -> None:
    fake = FakeLLMClient([DietaryPreferences(onboarding_state="none")])
    with pytest.raises(AssertionError):
        fake.text_json(PROMPT, RecipePreferences)
    with pytest.raises(AssertionError):
        FakeLLMClient([]).text_json(PROMPT, RecipePreferences)
