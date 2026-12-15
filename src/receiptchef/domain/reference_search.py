"""Reference dishes and lookup (C-19; BR-G2, BR-S1 in U3-D18, U3-D13)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from receiptchef.domain.ingredients import names_match
from receiptchef.domain.models import Cuisine, FrozenModel

ReferenceCuisine = Literal["chinese", "italian", "mexican"]
DEFAULT_LIMIT = 6


class ReferenceDish(FrozenModel):
    name: str = Field(min_length=1, max_length=80)
    cuisine: ReferenceCuisine
    typical_ingredients: list[str] = Field(min_length=3, max_length=15)
    typical_minutes: int = Field(ge=5, le=180)


class ReferenceData(FrozenModel):
    format_version: Literal[1] = 1
    reviewed_by: str | None = None
    notes: list[str] = Field(default_factory=list)
    dishes: list[ReferenceDish]

    @model_validator(mode="after")
    def _unique_names(self) -> ReferenceData:
        seen: set[str] = set()
        for dish in self.dishes:
            key = dish.name.casefold()
            if key in seen:
                raise ValueError(f"duplicate reference dish: {dish.name}")
            seen.add(key)
        return self


def overlap(dish: ReferenceDish, ingredients: list[str]) -> int:
    """Typical ingredients of `dish` that match any of `ingredients` (BR-S1)."""
    return sum(1 for t in dish.typical_ingredients if any(names_match(t, i) for i in ingredients))


def find_references(
    cuisine: Cuisine, ingredients: list[str], data: ReferenceData, limit: int = DEFAULT_LIMIT
) -> list[ReferenceDish]:
    """Up to `limit` dishes of the cuisine (any for No preference), most overlap first;
    ties keep file order."""
    pool = [
        d for d in data.dishes if cuisine == Cuisine.NO_PREFERENCE or d.cuisine == cuisine.value
    ]
    ranked = sorted(pool, key=lambda d: -overlap(d, ingredients))  # sorted() is stable
    return ranked[: max(limit, 0)]
