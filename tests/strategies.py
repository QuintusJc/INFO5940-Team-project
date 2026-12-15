"""Central Hypothesis strategies for domain types (PBT-07).

Each unit adds strategies for the models it introduces.
"""

from __future__ import annotations

from fractions import Fraction
from typing import get_args

from hypothesis import strategies as st

from receiptchef.domain.dietary import DietaryTerms, TermEntry
from receiptchef.domain.followup import FollowUpContext
from receiptchef.domain.ingredients import TableRow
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
from receiptchef.domain.reference_search import ReferenceData, ReferenceDish
from receiptchef.domain.requests import PlanRequest
from receiptchef.domain.results import ImageExtraction, LLMResponse, PipelineResult
from receiptchef.services.planner_service import PlannerState
from receiptchef.services.prompts import (
    ChatReplySchema,
    ExplanationSchema,
    GeneratedDish,
    GeneratedIngredient,
    GenerationSchema,
    ReceiptExtractionSchema,
    ReceiptLineSchema,
)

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


# --- U2 Receipt Intake (PBT-07) ------------------------------------------------------------
# A small pool of realistic names (with case, plural and spacing variants) makes duplicates
# actually occur; mixed with arbitrary names for edge cases.
NAME_POOL = (
    "eggs",
    "Eggs",
    "egg",
    "green onions",
    "Green Onion",
    "rice",
    "milk",
    " milk ",
    "garlic",
)


def pooled_names() -> st.SearchStrategy[str]:
    return st.sampled_from(NAME_POOL) | names().filter(lambda n: n.strip() != "")


@st.composite
def items_for_image(draw: st.DrawFn, image_index: int) -> list[ExtractedItem]:
    return draw(
        st.lists(
            st.builds(
                ExtractedItem,
                image_index=st.just(image_index),
                raw_text=_text,
                ingredient_name=pooled_names(),
                quantity=quantities(),
                unit=st.none() | st.sampled_from(["lb", "oz", "ct"]),
                status=st.sampled_from(ItemStatus),
                explanation=st.none() | _text,
            ),
            max_size=8,
        )
    )


@st.composite
def image_extractions(draw: st.DrawFn) -> list[ImageExtraction]:
    """1-3 receipts with distinct indexes; only `ok` receipts carry items."""
    indexes = draw(st.lists(st.integers(0, 2), min_size=1, max_size=3, unique=True))
    result: list[ImageExtraction] = []
    for index in indexes:
        status = draw(
            st.sampled_from(["ok", "ok", "unreadable", "not_a_receipt", "invalid_output"])
        )
        items = draw(items_for_image(index)) if status == "ok" else []
        result.append(ImageExtraction(image_index=index, status=status, items=items))
    return result


@st.composite
def review_rows(draw: st.DrawFn, max_size: int = 12) -> list[IngredientRow]:
    """Rows with unique ids, pooled names, review flags and duplicate groups."""
    count = draw(st.integers(0, max_size))
    rows: list[IngredientRow] = []
    for i in range(count):
        source = draw(st.sampled_from(["receipt", "user"]))
        rows.append(
            IngredientRow(
                row_id=f"t{i}",
                name=draw(pooled_names()),
                on_receipt=draw(st.none() | st.sampled_from(["1 lb", "2", "0.5 oz"])),
                raw_text=draw(st.none() | _text),
                explanation=draw(st.none() | _text),
                needs_review=draw(st.booleans()),
                duplicate_group=draw(st.none() | st.sampled_from(["d1", "d2"])),
                source=source,
                source_index=draw(st.integers(0, 2)) if source == "receipt" else None,
            )
        )
    return rows


@st.composite
def table_edits(draw: st.DrawFn, previous: list[IngredientRow]) -> list[TableRow]:
    """What the table may return: some old rows (renamed, blanked, too long), plus new rows."""
    kept = (
        draw(st.lists(st.sampled_from(previous), unique_by=lambda r: r.row_id)) if previous else []
    )
    name_change = st.none() | pooled_names() | st.just("") | st.just("x" * (MAX_NAME_CHARS + 1))
    edited: list[TableRow] = []
    for r in kept:
        change = draw(name_change)
        edited.append(
            TableRow(
                row_id=r.row_id, name=r.name if change is None else change, ok=draw(st.booleans())
            )
        )
    new_rows = draw(
        st.lists(
            st.builds(
                TableRow,
                row_id=st.none() | st.just("unknown-id"),
                name=st.none() | st.just("") | pooled_names() | st.just("y" * 70),
                ok=st.booleans(),
            ),
            max_size=5,
        )
    )
    return edited + new_rows


def receipt_lines() -> st.SearchStrategy[ReceiptLineSchema]:
    return st.builds(
        ReceiptLineSchema,
        raw_text=_non_blank.map(lambda t: t[:120]),
        ingredient_name=pooled_names(),
        quantity=quantities(),
        unit=st.none() | st.sampled_from(["lb", "oz", "", " "]),
        status=st.sampled_from(["food", "unclear", "non_food"]),
        explanation=st.none() | _text,
    )


def receipt_extractions() -> st.SearchStrategy[ReceiptExtractionSchema]:
    return st.builds(
        ReceiptExtractionSchema,
        image_kind=st.sampled_from(["receipt", "receipt", "other"]),
        items=st.lists(receipt_lines(), max_size=10),
    )


# --- U3 (PBT-07): generation schema, requests, terms, reference data -------------------------

_WORDS = ["peanut", "egg", "eggplant", "milk", "rice", "pork", "tomato", "garlic", "bread", "nut"]


def ingredient_words() -> st.SearchStrategy[str]:
    """Short names built from a small word pool, so term matches and misses both occur."""
    return st.lists(st.sampled_from(_WORDS), min_size=1, max_size=3).map(" ".join)


def generated_ingredients() -> st.SearchStrategy[GeneratedIngredient]:
    return st.builds(
        GeneratedIngredient,
        name=ingredient_words(),
        quantity=st.sampled_from(["1 cup", "200 g", "2 tbsp"]),
        estimated_kcal=st.integers(0, 5000),
        source=st.sampled_from(["confirmed", "assumed_pantry", "additional"]),
        allergen_tags=st.lists(st.sampled_from(DietaryOption), max_size=2),
        store_unit_hint=st.none() | st.just("1 bunch"),
    )


def generated_dishes() -> st.SearchStrategy[GeneratedDish]:
    return st.builds(
        GeneratedDish,
        name=ingredient_words(),
        cuisine=st.sampled_from(["chinese", "italian", "mexican"]),
        ingredients=st.lists(generated_ingredients(), min_size=1, max_size=5),
        steps=st.lists(ingredient_words(), min_size=1, max_size=3),
    )


def generation_schemas() -> st.SearchStrategy[GenerationSchema]:
    return st.builds(
        GenerationSchema,
        outcome=st.sampled_from(["plan", "insufficient_ingredients"]),
        dishes=st.lists(generated_dishes(), min_size=1, max_size=3),
        total_minutes=st.integers(1, 120),
        time_assumptions=st.lists(_text, max_size=2),
        conflict_explanation=st.none() | _text,
        other_restriction_conflicts=st.lists(ingredient_words(), max_size=1),
    )


def plan_requests() -> st.SearchStrategy[PlanRequest]:
    return st.builds(
        PlanRequest,
        source=st.just("generator"),
        confirmed=st.none()
        | st.builds(ConfirmedIngredientList, items=st.lists(ingredient_words(), max_size=6)),
        preferences=recipe_preferences(),
        dietary=dietary_preferences(),
    )


def term_entries() -> st.SearchStrategy[TermEntry]:
    return st.builds(
        TermEntry,
        terms=st.lists(st.sampled_from(_WORDS), max_size=3, unique=True),
        exceptions=st.lists(st.sampled_from(["peanut milk", "rice bread", "nut milk"]), max_size=1),
        includes=st.just([]),
    )


@st.composite
def dietary_terms(draw: st.DrawFn) -> DietaryTerms:
    """Small hand-made-style term sets; a few acyclic includes (vegan -> dairy, eggs)."""
    options = {o: draw(term_entries()) for o in DietaryOption}
    if draw(st.booleans()):
        vegan = options[DietaryOption.VEGAN]
        options[DietaryOption.VEGAN] = vegan.model_copy(
            update={"includes": [DietaryOption.DAIRY, DietaryOption.EGGS]}
        )
    return DietaryTerms(reviewed_by=draw(st.none() | st.just("team")), options=options)


def reference_dishes() -> st.SearchStrategy[ReferenceDish]:
    return st.builds(
        ReferenceDish,
        name=st.text(alphabet="abcdefghij ", min_size=1, max_size=20).filter(str.strip),
        cuisine=st.sampled_from(["chinese", "italian", "mexican"]),
        typical_ingredients=st.lists(ingredient_words(), min_size=3, max_size=6),
        typical_minutes=st.integers(5, 180),
    )


def reference_data() -> st.SearchStrategy[ReferenceData]:
    return st.lists(reference_dishes(), max_size=12, unique_by=lambda d: d.name.casefold()).map(
        lambda dishes: ReferenceData(dishes=dishes)
    )


# --- U4 (PBT-07): follow-up contexts, chat replies, explanations, actions --------------------


def checked_plans() -> st.SearchStrategy[MealPlan]:
    """Plans as the pipeline returns them (from the generation schema, totals applied)."""
    from receiptchef.domain.calories import apply_totals
    from receiptchef.services.prompts import to_meal_plan

    return generation_schemas().map(lambda s: apply_totals(to_meal_plan(s))[0])


def follow_up_contexts() -> st.SearchStrategy[FollowUpContext]:
    return st.builds(
        FollowUpContext,
        plan=checked_plans(),
        confirmed=st.none()
        | st.builds(ConfirmedIngredientList, items=st.lists(ingredient_words(), max_size=6)),
        description=st.none() | st.just("something warm"),
        preferences=recipe_preferences(),
        dietary=dietary_preferences(),
        conversation=st.lists(chat_turns(), max_size=8),
        source=st.sampled_from(["generator", "planner"]),
    )


def chat_replies() -> st.SearchStrategy[ChatReplySchema]:
    return st.builds(
        ChatReplySchema,
        kind=st.sampled_from(["answer", "plan_change", "declined"]),
        text=_non_blank.map(lambda t: t[:800]),
        change=st.none() | ingredient_words() | st.just("add peanuts anyway"),
    )


def explanation_schemas() -> st.SearchStrategy[ExplanationSchema]:
    return st.builds(ExplanationSchema, text=_non_blank.map(lambda t: t[:800]))


@st.composite
def actions_for(draw: st.DrawFn, plan: MealPlan) -> FollowUpAction:
    """A valid action for `plan` (inputs that pass `validate_action`)."""
    kind = draw(
        st.sampled_from(
            [
                "replace_ingredient",
                "different_dish",
                "change_dish_count",
                "adjust_preferences",
                "explain_step",
                "other_meals",
                "identify_additional",
            ]
        )
    )
    dish = draw(st.integers(0, len(plan.dishes) - 1))
    fields: dict[str, object] = {"kind": kind}
    if kind in {"replace_ingredient", "different_dish", "explain_step"}:
        fields["dish_index"] = dish
    if kind == "replace_ingredient":
        fields["ingredient_name"] = draw(
            st.sampled_from([i.name for i in plan.dishes[dish].ingredients])
        )
        fields["replacement"] = draw(st.none() | ingredient_words())
    if kind == "explain_step":
        fields["step_index"] = draw(st.integers(0, len(plan.dishes[dish].steps) - 1))
    if kind == "change_dish_count":
        current = len(plan.dishes)
        new = draw(st.sampled_from([n for n in (1, 2, 3) if n != current]))
        fields["new_dish_count"] = new
        if new < current:
            fields["drop_dish_indexes"] = draw(
                st.permutations(list(range(current))).map(lambda p: sorted(p[: current - new]))
            )
    if kind == "adjust_preferences":
        fields["new_preferences"] = draw(recipe_preferences())
    return FollowUpAction.model_validate(fields)


# --- U5 Planner (PBT-07) -----------------------------------------------------------------------

U5_UNITS = ["cup", "cups", "clove", "cloves", "tbsp", "tablespoons", "g", "", "bunch"]


def amounts() -> st.SearchStrategy[Fraction]:
    """Whole numbers, halves and quarters: exact in the 2-decimal display."""
    return st.builds(lambda n, d: Fraction(n, d), st.integers(1, 40), st.sampled_from([1, 2, 4]))


def amount_text(value: Fraction) -> str:
    if value.denominator == 1:
        return str(value.numerator)
    whole, part = divmod(value.numerator, value.denominator)
    fraction = f"{part}/{value.denominator}"
    return f"{whole} {fraction}" if whole else fraction


def quantity_texts() -> st.SearchStrategy[str]:
    free = st.sampled_from(["to taste", "a pinch", "as needed", "some"])
    numbered = st.builds(
        lambda a, u: f"{amount_text(a)} {u}".strip(), amounts(), st.sampled_from(U5_UNITS)
    )
    return numbered | free


def shopping_plans() -> st.SearchStrategy[MealPlan]:
    """Checked plans whose quantities come from `quantity_texts` (repeats are common)."""

    def requantify(plan: MealPlan, data: st.DataObject) -> MealPlan:
        dishes = [
            d.model_copy(
                update={
                    "ingredients": [
                        i.model_copy(update={"quantity": data.draw(quantity_texts())})
                        for i in d.ingredients
                    ]
                }
            )
            for d in plan.dishes
        ]
        return plan.model_copy(update={"dishes": dishes})

    return st.builds(requantify, checked_plans(), st.data())


def planner_states() -> st.SearchStrategy[PlannerState]:
    return st.builds(
        PlannerState,
        result=st.builds(
            PipelineResult, status=st.just("ok"), plan=checked_plans(), generation_calls=st.just(1)
        ),
        preferences=recipe_preferences(),
        confirmed=st.none() | confirmed_lists(),
    )
