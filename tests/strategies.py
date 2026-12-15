"""Central Hypothesis strategies for domain types (PBT-07).

Each unit adds strategies for the models it introduces.
"""

from __future__ import annotations

from typing import get_args

from hypothesis import strategies as st

from receiptchef.domain.models import (
    MAX_NAME_CHARS,
    MAX_OTHER_TEXT_CHARS,
    CalorieRange,
    ChatTurn,
    CheckProblem,
    ConfirmedIngredientList,
    Cuisine,
    DietaryOption,
    DietaryPreferences,
    Dish,
    ErrorKind,
    ExtractedItem,
    FollowUpAction,
    IngredientRow,
    ItemStatus,
    MealPlan,
    PreparedImage,
    PromptMessage,
    PromptParts,
    RecipeIngredient,
    RecipePreferences,
    ShoppingList,
    ShoppingListItem,
)
from receiptchef.domain.results import LLMResponse

ERROR_KINDS: tuple[ErrorKind, ...] = get_args(ErrorKind)

# Printable text without surrogates, so JSON round-trips are exact.
_text = st.text(alphabet=st.characters(blacklist_categories=("Cs", "Cc")), min_size=0, max_size=40)
_non_blank = _text.filter(lambda s: s.strip() != "")


def names() -> st.SearchStrategy[str]:
    return st.text(
        alphabet=st.characters(blacklist_categories=("Cs", "Cc")),
        min_size=1,
        max_size=MAX_NAME_CHARS,
    )


def other_texts() -> st.SearchStrategy[str | None]:
    """Already-normalized optional free text (stripped, 1-200 chars) or None."""
    return st.none() | st.text(
        alphabet=st.characters(blacklist_categories=("Cs", "Cc", "Zs", "Zl", "Zp")),
        min_size=1,
        max_size=MAX_OTHER_TEXT_CHARS,
    )


def raw_other_texts() -> st.SearchStrategy[str | None]:
    """Unnormalized form input, including blanks and padding."""
    return st.none() | st.text(max_size=MAX_OTHER_TEXT_CHARS - 10).map(lambda s: f"  {s}\n")


def dietary_options() -> st.SearchStrategy[frozenset[DietaryOption]]:
    return st.frozensets(st.sampled_from(DietaryOption))


@st.composite
def dietary_preferences(draw: st.DrawFn) -> DietaryPreferences:
    state = draw(st.sampled_from(["saved", "none", "skipped"]))
    if state != "saved":
        return DietaryPreferences(onboarding_state=state)
    return DietaryPreferences(
        options=draw(dietary_options()), other_text=draw(other_texts()), onboarding_state="saved"
    )


def preferences_inputs() -> st.SearchStrategy[tuple[frozenset[DietaryOption], str | None, str]]:
    return st.tuples(
        dietary_options(), raw_other_texts(), st.sampled_from(["save", "none", "skip"])
    )


@st.composite
def prompt_parts(draw: st.DrawFn) -> PromptParts:
    middle = draw(
        st.lists(
            st.builds(PromptMessage, role=st.sampled_from(["user", "assistant"]), text=_non_blank),
            max_size=3,
        )
    )
    first = PromptMessage(role="user", text=draw(_non_blank))
    last = PromptMessage(role="user", text=draw(_non_blank))
    return PromptParts(system=draw(_non_blank), messages=[first, *middle, last])


def prepared_images() -> st.SearchStrategy[PreparedImage]:
    return st.builds(
        PreparedImage,
        data=st.binary(min_size=1, max_size=256),
        media_type=st.sampled_from(["image/jpeg", "image/png", "image/webp"]),
    )


def quantities() -> st.SearchStrategy[float | None]:
    return st.none() | st.floats(min_value=0, max_value=1e6, allow_nan=False, allow_infinity=False)


def extracted_items() -> st.SearchStrategy[ExtractedItem]:
    return st.builds(
        ExtractedItem,
        image_index=st.integers(0, 2),
        raw_text=_text,
        ingredient_name=names(),
        quantity=quantities(),
        unit=st.none() | _text,
        status=st.sampled_from(ItemStatus),
        explanation=st.none() | _text,
    )


def ingredient_rows() -> st.SearchStrategy[IngredientRow]:
    return st.builds(
        IngredientRow,
        row_id=_non_blank,
        name=names(),
        on_receipt=st.none() | _text,
        raw_text=st.none() | _text,
        explanation=st.none() | _text,
        needs_review=st.booleans(),
        duplicate_group=st.none() | _text,
        source=st.sampled_from(["receipt", "user"]),
        source_index=st.none() | st.integers(0, 2),
    )


def recipe_preferences() -> st.SearchStrategy[RecipePreferences]:
    return st.builds(
        RecipePreferences,
        dish_count=st.sampled_from([1, 2, 3]),
        max_total_minutes=st.sampled_from([15, 30, 45, 60]),
        calorie_range=st.sampled_from(CalorieRange),
        cuisine=st.sampled_from(Cuisine),
    )


def recipe_ingredients() -> st.SearchStrategy[RecipeIngredient]:
    return st.builds(
        RecipeIngredient,
        name=names(),
        quantity=_text,
        estimated_kcal=st.integers(0, 3000),
        source=st.sampled_from(["confirmed", "assumed_pantry", "additional"]),
        allergen_tags=st.lists(st.sampled_from(DietaryOption), max_size=3),
        store_unit_hint=st.none() | _text,
    )


def dishes() -> st.SearchStrategy[Dish]:
    return st.builds(
        Dish,
        name=_non_blank,
        cuisine=st.sampled_from(Cuisine),
        ingredients=st.lists(recipe_ingredients(), max_size=5),
        steps=st.lists(_text, max_size=5),
        kcal=st.none() | st.integers(0, 5000),
    )


def meal_plans() -> st.SearchStrategy[MealPlan]:
    return st.builds(
        MealPlan,
        dishes=st.lists(dishes(), min_size=1, max_size=3),
        total_minutes=st.integers(0, 240),
        time_assumptions=st.lists(_text, max_size=3),
        total_kcal=st.none() | st.integers(0, 15000),
        is_plan_b=st.booleans(),
        changes_from_request=st.lists(_text, max_size=3),
        purchase_label=st.sampled_from(["confirmed_only", "requires_purchases"]),
    )


def check_problems() -> st.SearchStrategy[CheckProblem]:
    return st.builds(
        CheckProblem,
        kind=st.sampled_from(
            [
                "time",
                "calories",
                "cuisine",
                "dish_count",
                "dietary",
                "unconfirmed_ingredient",
                "invalid_estimate",
            ]
        ),
        dish_index=st.none() | st.integers(0, 2),
        detail=_text,
    )


def shopping_lists() -> st.SearchStrategy[ShoppingList]:
    item = st.builds(
        ShoppingListItem,
        name=names(),
        combined_quantity=_text,
        store_unit_hint=st.none() | _text,
        already_have=st.booleans(),
        auto_marked=st.booleans(),
    )
    return st.builds(
        ShoppingList, to_buy=st.lists(item, max_size=4), already_have=st.lists(item, max_size=4)
    )


def follow_up_actions() -> st.SearchStrategy[FollowUpAction]:
    return st.builds(
        FollowUpAction,
        kind=st.sampled_from(
            [
                "replace_ingredient",
                "different_dish",
                "change_dish_count",
                "adjust_preferences",
                "explain_step",
                "other_meals",
                "identify_additional",
            ]
        ),
        dish_index=st.none() | st.integers(0, 2),
        ingredient_name=st.none() | names(),
        step_index=st.none() | st.integers(0, 10),
        replacement=st.none() | names(),
        new_dish_count=st.none() | st.integers(1, 3),
        drop_dish_index=st.none() | st.integers(0, 2),
        new_preferences=st.none() | recipe_preferences(),
    )


def chat_turns() -> st.SearchStrategy[ChatTurn]:
    return st.builds(ChatTurn, role=st.sampled_from(["user", "assistant"]), text=_text)


def confirmed_lists() -> st.SearchStrategy[ConfirmedIngredientList]:
    return st.builds(ConfirmedIngredientList, items=st.lists(names(), max_size=60))


def llm_responses() -> st.SearchStrategy[LLMResponse[DietaryPreferences]]:
    ok = dietary_preferences().map(LLMResponse[DietaryPreferences].ok)
    failed = st.tuples(
        st.sampled_from(["unavailable", "invalid_output"]), st.sampled_from(ERROR_KINDS)
    ).map(lambda t: LLMResponse[DietaryPreferences](status=t[0], error_kind=t[1]))
    return ok | failed
