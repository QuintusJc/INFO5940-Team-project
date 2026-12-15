"""Service container (U1-D13, U3-D22). Later units add their services as fields."""

from __future__ import annotations

from dataclasses import dataclass

from receiptchef.domain.dietary import DietaryTerms
from receiptchef.domain.ingredient_art import IconCatalog
from receiptchef.domain.reference_search import ReferenceData
from receiptchef.infra.llm_client import LLMClient
from receiptchef.services.extraction_service import ReceiptExtractionService
from receiptchef.services.recipe_pipeline import RecipePipeline


@dataclass(frozen=True)
class Services:
    llm_client: LLMClient
    extraction: ReceiptExtractionService
    pipeline: RecipePipeline
    icons: IconCatalog | None = None  # (Could) C-27


def make_services(
    llm: LLMClient,
    reference: ReferenceData,
    terms: DietaryTerms,
    icons: IconCatalog | None = None,
) -> Services:
    """Build every service from one model client and the loaded data (app shell, UI tests)."""
    return Services(
        llm_client=llm,
        extraction=ReceiptExtractionService(llm),
        pipeline=RecipePipeline(llm, reference, terms),
        icons=icons,
    )
