"""C-08 ReceiptExtractionService with FakeLLMClient (BR-X1 to BR-X8, BR-V1, BR-V2).

US-UPL-02 Scenarios 1 and 4, US-UPL-03 Scenarios 1-3, US-TRU-02 Scenarios 2 and 4.
"""

from __future__ import annotations

import logging

import pytest

from receiptchef.domain.ingredients import REDACTED
from receiptchef.domain.models import IngredientRow, PreparedImage
from receiptchef.domain.results import LLMResponse
from receiptchef.infra.logging_setup import LOGGER_NAME
from receiptchef.services.extraction_service import ReceiptExtractionService, to_item
from receiptchef.services.prompts import ReceiptExtractionSchema, ReceiptLineSchema
from tests.fakes.fake_llm_client import FakeLLMClient

IMAGES = [PreparedImage(data=bytes([i + 1]), media_type="image/jpeg") for i in range(3)]
SCHEMA = "vision:ReceiptExtractionSchema"


def line(raw: str, name: str, status: str = "food", **kw: object) -> ReceiptLineSchema:
    return ReceiptLineSchema(raw_text=raw, ingredient_name=name, status=status, **kw)  # type: ignore[arg-type]


def receipt(*lines: ReceiptLineSchema) -> ReceiptExtractionSchema:
    return ReceiptExtractionSchema(image_kind="receipt", items=list(lines))


OTHER = ReceiptExtractionSchema(image_kind="other", items=[])
INVALID = LLMResponse[ReceiptExtractionSchema].invalid("validation")
DOWN = LLMResponse[ReceiptExtractionSchema].unavailable("timeout")


def test_three_receipts_in_order_with_progress() -> None:
    """BR-X1, US-UPL-02 Scenario 1; Journey A step 2."""
    fake = FakeLLMClient(
        [
            receipt(line("LG EGGS", "eggs"), line("BAG FEE", "bag", "non_food")),
            receipt(line("GRN ONION BCH", "green onions", "unclear", explanation="scallions")),
            receipt(line("WBO LG BRN EGG", "eggs", quantity=12)),
        ]
    )
    progress: list[tuple[int, int]] = []
    result = ReceiptExtractionService(fake).extract(
        IMAGES, on_progress=lambda p, t: progress.append((p, t))
    )
    assert progress == [(1, 3), (2, 3), (3, 3)]
    assert fake.calls == [SCHEMA] * 3 and fake.images == IMAGES
    assert [e.status for e in result.per_image] == ["ok", "ok", "ok"]
    assert [r.name for r in result.rows] == ["eggs", "green onions", "eggs"]
    assert result.rows[0].duplicate_group == result.rows[2].duplicate_group is not None
    assert result.rows[1].needs_review and result.rows[1].explanation == "scallions"


def test_invalid_then_valid_uses_two_calls() -> None:
    """FR-2.8, US-UPL-02 Scenario 4."""
    fake = FakeLLMClient([INVALID, receipt(line("RICE", "rice"))])
    result = ReceiptExtractionService(fake).extract(IMAGES[:1])
    assert len(fake.calls) == 2 and result.per_image[0].status == "ok"


def test_invalid_twice_names_the_image_and_keeps_others() -> None:
    """US-UPL-02 Scenario 4, US-UPL-03 Scenario 1 (A-4)."""
    fake = FakeLLMClient(
        [
            receipt(line("RICE", "rice")),
            INVALID,
            LLMResponse[ReceiptExtractionSchema].invalid("max_tokens"),
            receipt(line("MILK", "milk")),
        ]
    )
    result = ReceiptExtractionService(fake).extract(IMAGES)
    assert len(fake.calls) == 4
    failed = result.per_image[1]
    assert (failed.status, failed.error_kind, failed.items) == ("invalid_output", "max_tokens", [])
    assert [r.name for r in result.rows] == ["rice", "milk"]
    assert [r.source_index for r in result.rows] == [0, 2]


def test_unavailable_is_not_retried_again() -> None:
    """BR-X3: the client already retried once (BR-L2)."""
    fake = FakeLLMClient([DOWN])
    result = ReceiptExtractionService(fake).extract(IMAGES[:1])
    assert len(fake.calls) == 1
    assert (result.per_image[0].status, result.per_image[0].error_kind) == (
        "unavailable",
        "timeout",
    )


@pytest.mark.parametrize(
    ("response", "status"),
    [(OTHER, "not_a_receipt"), (receipt(), "unreadable")],
)
def test_not_a_receipt_and_unreadable(response: ReceiptExtractionSchema, status: str) -> None:
    """D-7, US-UPL-03 Scenarios 1-2: no items from that image."""
    result = ReceiptExtractionService(FakeLLMClient([response])).extract(IMAGES[:1])
    assert result.per_image[0].status == status and result.rows == []


def test_payment_and_loyalty_numbers_never_reach_rows() -> None:
    """US-TRU-02 Scenario 2 (BR-V1, BR-V2)."""
    fake = FakeLLMClient(
        [
            receipt(
                line("VISA XXXXXXXXXXXX1234", "XXXXXXXXXXXX1234", "non_food"),
                line("SHOPPERS CLUB 440012345678", "440012345678"),
                line("CHICKEN 4011 2233 4455 6677", "chicken", explanation="card 4011223344556677"),
            )
        ]
    )
    result = ReceiptExtractionService(fake).extract(IMAGES[:1])
    assert [r.name for r in result.rows] == ["chicken"]
    shown = " ".join(f"{r.name} {r.raw_text} {r.explanation}" for r in result.rows)
    assert "4011" not in shown and REDACTED in shown


def test_blank_unit_and_explanation_become_none_and_long_names_are_cut() -> None:
    """U2-D15."""
    item = to_item(line("X", "a" * 50 + " 12345678", unit=" ", explanation=""), 0)
    assert item is not None and item.unit is None and item.explanation is None
    assert item.ingredient_name == ("a" * 50 + " " + REDACTED)[:60]


def test_extract_one_and_merge_into_keep_edits() -> None:
    """US-UPL-03 Scenario 3: only the replacement is read; earlier edits stay."""
    service = ReceiptExtractionService(
        FakeLLMClient([receipt(line("EGGS", "eggs"), line("OIL", "olive oil"))])
    )
    existing = [
        IngredientRow(row_id="r1-1", name="eggs (edited)", source="receipt", source_index=0),
        IngredientRow(row_id="u1", name="olive oil", source="user"),
    ]
    new = service.extract_one(IMAGES[1], 1)
    rows = service.merge_into(existing, new)
    assert [r.name for r in rows] == ["eggs (edited)", "olive oil", "eggs", "olive oil"]
    assert rows[1].duplicate_group == rows[3].duplicate_group is not None
    assert rows[0].duplicate_group is None  # "eggs (edited)" is a different name now


def test_log_line_has_counts_and_no_receipt_text(caplog: pytest.LogCaptureFixture) -> None:
    """BR-X8, US-TRU-02 Scenario 4."""
    fake = FakeLLMClient(
        [receipt(line("GRN ONION BCH", "green onions", "unclear"), line("RICE", "rice"))]
    )
    logging.getLogger(LOGGER_NAME).propagate = True  # let caplog see the records
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        ReceiptExtractionService(fake).extract(IMAGES[:1])
    lines = [r.getMessage() for r in caplog.records if r.name == LOGGER_NAME]
    assert any(
        "stage=extraction step=receipt" in m and "item_count=2" in m and "unclear_count=1" in m
        for m in lines
    )
    joined = "\n".join(lines).lower()
    assert "onion" not in joined and "rice" not in joined and "grn" not in joined
