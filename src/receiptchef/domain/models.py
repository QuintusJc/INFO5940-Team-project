"""Shared domain models (C-13).

Pure data with validation only: no I/O and no imports from other project layers.
Design: aidlc-docs/construction/u1-foundation/functional-design/domain-entities.md
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

MAX_NAME_CHARS = 60
MAX_LIST_ITEMS = 60
MAX_OTHER_TEXT_CHARS = 200
MAX_USER_TEXT_CHARS = 500
MAX_IMAGE_BYTES = 10 * 1024 * 1024


class FrozenModel(BaseModel):
    """Base for every domain model: immutable, no unknown fields (U1-D1)."""

    model_config = ConfigDict(frozen=True, extra="forbid")


def _strip_to_none(value: object) -> object:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped or None
    return value


OptionalText = Annotated[
    Annotated[str, Field(max_length=MAX_OTHER_TEXT_CHARS)] | None,
    BeforeValidator(_strip_to_none),
]
IngredientName = Annotated[str, Field(min_length=1, max_length=MAX_NAME_CHARS)]

# Fixed set of failure kinds (U1-D4): never carries prompt, receipt, or key text.
ErrorKind = Literal[
    "network",
    "timeout",
    "rate_limit",
    "auth",
    "server",
    "api_error",
    "validation",
    "max_tokens",
    "refusal",
    "sample_mode",
]


class Cuisine(StrEnum):
    CHINESE = "chinese"
    ITALIAN = "italian"
    MEXICAN = "mexican"
    NO_PREFERENCE = "no_preference"


class CalorieRange(StrEnum):
    BELOW_400 = "below_400"
    FROM_400_TO_600 = "from_400_to_600"
    FROM_600_TO_800 = "from_600_to_800"
    NO_PREFERENCE = "no_preference"


class ItemStatus(StrEnum):
    FOOD = "food"
    UNCLEAR = "unclear"
    NON_FOOD = "non_food"


class DietaryOption(StrEnum):
    PEANUTS = "peanuts"
    TREE_NUTS = "tree_nuts"
    DAIRY = "dairy"
    EGGS = "eggs"
    GLUTEN = "gluten"
    SHELLFISH = "shellfish"
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    HALAL = "halal"
    NO_PORK = "no_pork"
    NO_BEEF = "no_beef"


DIETARY_LABELS: dict[DietaryOption, str] = {
    DietaryOption.PEANUTS: "Peanuts",
    DietaryOption.TREE_NUTS: "Tree nuts",
    DietaryOption.DAIRY: "Dairy",
    DietaryOption.EGGS: "Eggs",
    DietaryOption.GLUTEN: "Gluten",
    DietaryOption.SHELLFISH: "Shellfish",
    DietaryOption.VEGETARIAN: "Vegetarian",
    DietaryOption.VEGAN: "Vegan",
    DietaryOption.HALAL: "Halal",
    DietaryOption.NO_PORK: "No pork",
    DietaryOption.NO_BEEF: "No beef",
}

OnboardingState = Literal["saved", "none", "skipped"]
PreferencesAction = Literal["save", "none", "skip"]


class DietaryPreferences(FrozenModel):
    options: frozenset[DietaryOption] = frozenset()
    other_text: OptionalText = None
    onboarding_state: OnboardingState

    @model_validator(mode="after")
    def _empty_unless_saved(self) -> DietaryPreferences:
        # BR-P3: "none" and "skipped" never carry options or text.
        if self.onboarding_state != "saved" and (self.options or self.other_text):
            raise ValueError("only saved preferences may contain options or text")
        return self


def make_preferences(
    options: frozenset[DietaryOption] | set[DietaryOption],
    other_text: str | None,
    action: PreferencesAction,
) -> DietaryPreferences:
    """Build preferences from a form action (BR-P2)."""
    if action == "none":
        return DietaryPreferences(onboarding_state="none")
    if action == "skip":
        return DietaryPreferences(onboarding_state="skipped")
    text = _strip_to_none(other_text)
    if not options and text is None:
        return DietaryPreferences(onboarding_state="none")
    return DietaryPreferences(options=frozenset(options), other_text=text, onboarding_state="saved")


class PreferencesFile(FrozenModel):
    """On-disk wrapper for the preferences JSON (U1-D2)."""

    schema_version: Literal[1] = 1
    preferences: DietaryPreferences


class PromptMessage(FrozenModel):
    role: Literal["user", "assistant"]
    text: str = Field(min_length=1)


class PromptParts(FrozenModel):
    """System text plus messages; user content sits in delimited data blocks (U1-D3)."""

    system: str = Field(min_length=1)
    messages: list[PromptMessage] = Field(min_length=1)

    @model_validator(mode="after")
    def _starts_and_ends_with_user(self) -> PromptParts:
        if self.messages[0].role != "user" or self.messages[-1].role != "user":
            raise ValueError("messages must start and end with a user message")
        return self


ImageMediaType = Literal["image/jpeg", "image/png", "image/webp"]


class PreparedImage(FrozenModel):
    """An image ready to send, kept in memory only (NFR-2.2)."""

    model_config = ConfigDict(
        frozen=True, extra="forbid", ser_json_bytes="base64", val_json_bytes="base64"
    )

    data: bytes = Field(min_length=1, max_length=MAX_IMAGE_BYTES)
    media_type: ImageMediaType


class ExtractedItem(FrozenModel):
    image_index: int = Field(ge=0, le=2)
    raw_text: str
    ingredient_name: IngredientName
    quantity: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    unit: str | None = None
    status: ItemStatus
    explanation: str | None = None


class IngredientRow(FrozenModel):
    row_id: str = Field(min_length=1)
    name: IngredientName
    on_receipt: str | None = None
    raw_text: str | None = None
    explanation: str | None = None
    needs_review: bool = False
    duplicate_group: str | None = None
    source: Literal["receipt", "user"]
    source_index: int | None = Field(default=None, ge=0, le=2)


class ConfirmedIngredientList(FrozenModel):
    items: list[IngredientName] = Field(max_length=MAX_LIST_ITEMS)


class RecipePreferences(FrozenModel):
    dish_count: Literal[1, 2, 3]
    max_total_minutes: Literal[15, 30, 45, 60]
    calorie_range: CalorieRange
    cuisine: Cuisine


class RecipeIngredient(FrozenModel):
    name: IngredientName
    quantity: str
    estimated_kcal: int = Field(ge=0)
    source: Literal["confirmed", "assumed_pantry", "additional"]
    allergen_tags: list[DietaryOption] = Field(default_factory=list)
    store_unit_hint: str | None = None


class Dish(FrozenModel):
    name: str = Field(min_length=1)
    cuisine: Cuisine
    ingredients: list[RecipeIngredient]
    steps: list[str]
    kcal: int | None = None  # filled by calories.py, never by the model (U1-D5)


class MealPlan(FrozenModel):
    dishes: list[Dish] = Field(min_length=1, max_length=3)
    total_minutes: int = Field(ge=0)
    time_assumptions: list[str] = Field(default_factory=list)
    total_kcal: int | None = None
    is_plan_b: bool = False
    changes_from_request: list[str] = Field(default_factory=list)
    purchase_label: Literal["confirmed_only", "requires_purchases"]


class CheckProblem(FrozenModel):
    kind: Literal[
        "time",
        "calories",
        "cuisine",
        "dish_count",
        "dietary",
        "unconfirmed_ingredient",
        "invalid_estimate",
    ]
    dish_index: int | None = None
    detail: str


class ShoppingListItem(FrozenModel):
    name: IngredientName
    combined_quantity: str
    store_unit_hint: str | None = None
    already_have: bool = False
    auto_marked: bool = False


class ShoppingList(FrozenModel):
    to_buy: list[ShoppingListItem] = Field(default_factory=list)
    already_have: list[ShoppingListItem] = Field(default_factory=list)


class FollowUpAction(FrozenModel):
    kind: Literal[
        "replace_ingredient",
        "different_dish",
        "change_dish_count",
        "adjust_preferences",
        "explain_step",
        "other_meals",
        "identify_additional",
    ]
    dish_index: int | None = None
    ingredient_name: str | None = None
    step_index: int | None = None
    replacement: str | None = Field(default=None, max_length=MAX_NAME_CHARS)
    new_dish_count: int | None = None
    drop_dish_index: int | None = None
    drop_dish_indexes: list[int] = Field(default_factory=list)  # [U4] U4-D3
    new_preferences: RecipePreferences | None = None


class ChatTurn(FrozenModel):
    role: Literal["user", "assistant"]
    text: str

    @model_validator(mode="after")
    def _user_text_limit(self) -> ChatTurn:
        if self.role == "user" and len(self.text) > MAX_USER_TEXT_CHARS:
            raise ValueError("chat messages are limited to 500 characters")
        return self
