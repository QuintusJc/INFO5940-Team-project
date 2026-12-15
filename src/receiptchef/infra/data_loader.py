"""Bundled data loading (C-25): generic load-and-validate helper; typed loaders build on it."""

from __future__ import annotations

from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from receiptchef.domain.dietary import DietaryTerms
from receiptchef.domain.ingredient_art import IconCatalog
from receiptchef.domain.models import PreparedImage
from receiptchef.domain.reference_search import ReferenceData
from receiptchef.infra.sample_llm_client import SampleResponses

M = TypeVar("M", bound=BaseModel)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data"
ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
REFERENCE_RECIPES_PATH = DATA_DIR / "reference_recipes.json"
DIETARY_TERMS_PATH = DATA_DIR / "dietary_terms.json"
ICON_CATALOG_PATH = ASSETS_DIR / "ingredient-catalog.json"
ICON_DIR = ASSETS_DIR / "ingredients"
SAMPLE_PATH = DATA_DIR / "sample" / "journey_a.json"
PLACEHOLDER_IMAGE = ASSETS_DIR / "bag.webp"


class DataFileError(Exception):
    """A bundled data file is missing or does not match its model."""

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"{path.name}: {reason}")
        self.path = path
        self.reason = reason


def load_json_model(path: Path, model: type[M]) -> M:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise DataFileError(path, "cannot be read") from exc
    try:
        return model.model_validate_json(raw)
    except (ValidationError, ValueError) as exc:
        raise DataFileError(path, "does not match the expected format") from exc


def load_reference_recipes(path: Path = REFERENCE_RECIPES_PATH) -> ReferenceData:
    """Reference dishes (C-19); an unreviewed file is allowed (U3-D24)."""
    return load_json_model(path, ReferenceData)


def load_dietary_terms(path: Path = DIETARY_TERMS_PATH) -> DietaryTerms:
    """Team-reviewed dietary terms (C-18); refuses an unreviewed draft (U3-D4, R3-Q13 B)."""
    terms = load_json_model(path, DietaryTerms)
    if terms.reviewed_by is None or not terms.reviewed_by.strip():
        raise DataFileError(path, "has not been reviewed by the team (reviewed_by is empty)")
    return terms


def load_icon_catalog(path: Path = ICON_CATALOG_PATH, icon_dir: Path = ICON_DIR) -> IconCatalog:
    """(Could) Icon catalog (C-27); every listed file must exist."""
    catalog = load_json_model(path, IconCatalog)
    for entry in catalog.entries:
        if not (icon_dir / entry.file).is_file():
            raise DataFileError(path, f"lists a missing icon file ({entry.file})")
    return catalog


def load_sample_responses(path: Path = SAMPLE_PATH) -> SampleResponses:
    """(Could) Recorded responses for sample mode (C-28, D-14)."""
    return load_json_model(path, SampleResponses)


def placeholder_image(path: Path = PLACEHOLDER_IMAGE) -> PreparedImage:
    """(Could) The image passed to the sample extraction call (S-D3); never sent anywhere."""
    try:
        return PreparedImage(data=path.read_bytes(), media_type="image/webp")
    except OSError as exc:
        raise DataFileError(path, "cannot be read") from exc
