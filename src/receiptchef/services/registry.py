"""Service container (U1-D13). Later units add their services as fields."""

from __future__ import annotations

from dataclasses import dataclass

from receiptchef.infra.llm_client import LLMClient
from receiptchef.services.extraction_service import ReceiptExtractionService


@dataclass(frozen=True)
class Services:
    llm_client: LLMClient
    extraction: ReceiptExtractionService


def make_services(llm: LLMClient) -> Services:
    """Build every service from one model client (app shell and UI tests)."""
    return Services(llm_client=llm, extraction=ReceiptExtractionService(llm))
