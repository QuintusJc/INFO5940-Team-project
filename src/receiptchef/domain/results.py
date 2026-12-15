"""Result objects returned across layers (C-14, Q11 B)."""

from __future__ import annotations

from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, model_validator

from receiptchef.domain.followup import DishAdditional
from receiptchef.domain.models import (
    CheckProblem,
    DietaryPreferences,
    ErrorKind,
    ExtractedItem,
    FrozenModel,
    IngredientRow,
    MealPlan,
    PreparedImage,
)

M = TypeVar("M", bound=BaseModel)


class LLMResponse(FrozenModel, Generic[M]):
    """Outcome of one model call; never raises for API or validation failures."""

    status: Literal["ok", "unavailable", "invalid_output"]
    value: M | None = None
    error_kind: ErrorKind | None = None

    @model_validator(mode="after")
    def _consistent(self) -> LLMResponse[M]:
        # BR-L4
        if self.status == "ok":
            if self.value is None or self.error_kind is not None:
                raise ValueError("ok responses have a value and no error kind")
        elif self.value is not None or self.error_kind is None:
            raise ValueError("failed responses have an error kind and no value")
        return self

    @classmethod
    def ok(cls, value: M) -> LLMResponse[M]:
        return cls(status="ok", value=value)

    @classmethod
    def unavailable(cls, kind: ErrorKind) -> LLMResponse[M]:
        return cls(status="unavailable", error_kind=kind)

    @classmethod
    def invalid(cls, kind: ErrorKind) -> LLMResponse[M]:
        return cls(status="invalid_output", error_kind=kind)


class PrepareResult(FrozenModel):
    status: Literal["ok", "rejected"]
    image: PreparedImage | None = None
    reason: Literal["too_large", "unsupported_type", "unreadable"] | None = None


class ImageExtraction(FrozenModel):
    image_index: int
    status: Literal["ok", "unreadable", "not_a_receipt", "invalid_output", "unavailable"]
    items: list[ExtractedItem]
    error_kind: ErrorKind | None = None  # [U2] U2-D2: set for invalid_output / unavailable


class ExtractionResult(FrozenModel):
    per_image: list[ImageExtraction]
    rows: list[IngredientRow]


class PipelineResult(FrozenModel):
    status: Literal["ok", "plan_b", "insufficient_ingredients", "no_safe_plan", "unavailable"]
    plan: MealPlan | None = None
    conflict_explanation: str | None = None
    missing_ingredients: list[str] = []
    generation_calls: int = 0
    problems_last_attempt: list[CheckProblem] = []
    error_kind: ErrorKind | None = None


class FollowUpResult(FrozenModel):
    kind: Literal[
        "explanation", "plan_updated", "additional_list", "declined", "unavailable", "answer"
    ]  # [U4] "answer" added (U4-D13)
    text: str | None = None
    pipeline: PipelineResult | None = None
    additional: list[DishAdditional] = []  # [U4] U4-D4
    error_kind: ErrorKind | None = None  # [U4] U4-D4


class PreferencesLoadResult(FrozenModel):
    status: Literal["missing", "ok", "corrupt"]
    preferences: DietaryPreferences | None = None

    @model_validator(mode="after")
    def _preferences_only_when_ok(self) -> PreferencesLoadResult:
        if (self.status == "ok") != (self.preferences is not None):
            raise ValueError("preferences are present exactly when status is ok")
        return self
