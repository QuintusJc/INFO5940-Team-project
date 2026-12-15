"""ReceiptExtractionService (C-08): receipt images to ingredient rows.

Design: aidlc-docs/construction/u2-receipt-intake/ (business-rules.md BR-X1 to BR-X8, BR-V1, BR-V2,
U2-D4, U2-D15; nfr-design-patterns.md PU2-2, PU2-3).
"""

from __future__ import annotations

import time
from collections.abc import Callable

from receiptchef.domain.ingredients import (
    REDACTED,
    add_extraction,
    merge_extractions,
    redact_numbers,
)
from receiptchef.domain.models import (
    MAX_NAME_CHARS,
    ExtractedItem,
    IngredientRow,
    ItemStatus,
    PreparedImage,
)
from receiptchef.domain.results import ExtractionResult, ImageExtraction, LLMResponse
from receiptchef.infra.llm_client import LLMClient
from receiptchef.infra.logging_setup import log_event
from receiptchef.services.prompts import (
    ReceiptExtractionSchema,
    ReceiptLineSchema,
    receipt_extraction_prompt,
)

ProgressCallback = Callable[[int, int], None]


def _blank_to_none(text: str | None) -> str | None:
    if text is None:
        return None
    stripped = text.strip()
    return stripped or None


def to_item(line: ReceiptLineSchema, image_index: int) -> ExtractedItem | None:
    """Schema line -> ExtractedItem with the privacy guard applied (BR-V1, BR-V2, U2-D15)."""
    name = redact_numbers(line.ingredient_name).strip()[:MAX_NAME_CHARS].strip()
    if not name.replace(REDACTED, "").strip():
        return None
    explanation = _blank_to_none(line.explanation)
    return ExtractedItem(
        image_index=image_index,
        raw_text=redact_numbers(line.raw_text),
        ingredient_name=name,
        quantity=line.quantity,
        unit=_blank_to_none(line.unit),
        status=ItemStatus(line.status),
        explanation=redact_numbers(explanation) if explanation else None,
    )


class ReceiptExtractionService:
    def __init__(self, llm: LLMClient) -> None:
        self._llm = llm

    def extract(
        self, receipts: list[PreparedImage], on_progress: ProgressCallback | None = None
    ) -> ExtractionResult:
        """One call per receipt in upload order (+1 retry on invalid output), then merge."""
        per_image: list[ImageExtraction] = []
        for index, image in enumerate(receipts):
            if on_progress is not None:
                on_progress(index + 1, len(receipts))
            per_image.append(self.extract_one(image, index))
        return ExtractionResult(per_image=per_image, rows=merge_extractions(per_image))

    def extract_one(self, image: PreparedImage, image_index: int) -> ImageExtraction:
        """Read one receipt; never raises for model or validation failures (BR-X3 to BR-X5)."""
        started = time.monotonic()
        result = self._read(image, image_index)
        log_event(
            "extraction",
            "receipt",
            int((time.monotonic() - started) * 1000),
            error_kind=result.error_kind,
            item_count=len(result.items),
            unclear_count=sum(1 for i in result.items if i.status == ItemStatus.UNCLEAR),
        )
        return result

    def merge_into(
        self, existing: list[IngredientRow], new: ImageExtraction
    ) -> list[IngredientRow]:
        """Add a replaced or retried receipt's items without losing edits (BR-D5)."""
        return add_extraction(existing, new)

    def _read(self, image: PreparedImage, image_index: int) -> ImageExtraction:
        prompt = receipt_extraction_prompt()
        response: LLMResponse[ReceiptExtractionSchema] = self._llm.vision_json(
            prompt, image, ReceiptExtractionSchema
        )
        if response.status == "invalid_output":  # one retry per receipt (FR-2.8, U2-D4)
            response = self._llm.vision_json(prompt, image, ReceiptExtractionSchema)
        if response.status != "ok" or response.value is None:
            status = "unavailable" if response.status == "unavailable" else "invalid_output"
            return ImageExtraction(
                image_index=image_index, status=status, items=[], error_kind=response.error_kind
            )
        value = response.value
        if value.image_kind == "other":
            return ImageExtraction(image_index=image_index, status="not_a_receipt", items=[])
        if not value.items:
            return ImageExtraction(image_index=image_index, status="unreadable", items=[])
        items = [i for i in (to_item(line, image_index) for line in value.items) if i is not None]
        return ImageExtraction(image_index=image_index, status="ok", items=items)
