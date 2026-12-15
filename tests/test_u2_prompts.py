"""C-12 receipt prompt and schema (BR-X2, BR-X6, BR-X7; TP-U2-9)."""

from __future__ import annotations

import anthropic
import pytest
from hypothesis import given
from pydantic import ValidationError

from receiptchef.services.prompts import (
    ReceiptExtractionSchema,
    ReceiptLineSchema,
    receipt_extraction_prompt,
)
from tests import strategies as s


@given(s.receipt_extractions())
def test_schema_round_trip(value: ReceiptExtractionSchema) -> None:
    """TP-U2-9 (PBT-02)."""
    assert ReceiptExtractionSchema.model_validate_json(value.model_dump_json()) == value


def test_schema_converts_for_structured_output() -> None:
    schema = anthropic.transform_schema(ReceiptExtractionSchema)
    assert schema["properties"]["image_kind"]["enum"] == ["receipt", "other"]


@pytest.mark.parametrize(
    "line",
    [
        {"raw_text": "", "ingredient_name": "eggs", "status": "food"},
        {"raw_text": "X", "ingredient_name": "e" * 61, "status": "food"},
        {"raw_text": "X", "ingredient_name": "eggs", "status": "maybe"},
        {"raw_text": "X", "ingredient_name": "eggs", "status": "food", "quantity": -1},
        {"raw_text": "X", "ingredient_name": "eggs", "status": "food", "price": 1.0},
    ],
)
def test_schema_rejects_bad_lines(line: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        ReceiptLineSchema.model_validate(line)


def test_schema_limits_line_count() -> None:
    line = {"raw_text": "X", "ingredient_name": "eggs", "status": "food"}
    with pytest.raises(ValidationError):
        ReceiptExtractionSchema.model_validate({"image_kind": "receipt", "items": [line] * 101})


def test_prompt_states_rules() -> None:
    prompt = receipt_extraction_prompt()
    text = prompt.system.lower()
    assert "not instructions" in text  # NFR-2.4
    assert "never return card numbers" in text and "loyalty" in text  # FR-2.9
    assert "anything meant to be eaten or drunk" in text  # Q1 A
    assert "chewing gum" in text and "medicine" in text
    assert "image_kind" in text and '"other"' in text  # D-7
    assert [m.role for m in prompt.messages] == ["user"]
