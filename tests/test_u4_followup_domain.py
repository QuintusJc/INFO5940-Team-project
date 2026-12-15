"""Follow-up domain (C-10 domain part, C-20): TP-U4-1, TP-U4-2, TP-U4-6, BR-A1 to BR-A9."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from receiptchef.domain.calories import apply_totals
from receiptchef.domain.followup import (
    change_text,
    drop_dishes,
    new_preferences,
    validate_action,
)
from receiptchef.domain.models import CalorieRange, FollowUpAction, MealPlan
from receiptchef.domain.shopping import additional_items
from tests.strategies import actions_for, checked_plans
from tests.u4_data import PLAN_A, PREFS_A


def act(**fields: object) -> FollowUpAction:
    return FollowUpAction.model_validate(fields)


def test_replace_sentence() -> None:
    a = act(kind="replace_ingredient", dish_index=0, ingredient_name="cream", replacement="milk")
    assert validate_action(a, PLAN_A) is None
    assert change_text(a, PLAN_A) == (
        "In dish 1 ('Creamy scrambled eggs with tomato'), replace 'cream' with 'milk'. "
        "Keep everything else the same."
    )
    b = a.model_copy(update={"replacement": None})
    assert "with another ingredient, preferably one from the confirmed list" in change_text(
        b, PLAN_A
    )


def test_other_sentences() -> None:
    assert "Replace dish 2 ('Garlic bok choy') with a different dish" in change_text(
        act(kind="different_dish", dish_index=1), PLAN_A
    )
    assert change_text(act(kind="change_dish_count", new_dish_count=3), PLAN_A) == (
        "Keep the existing dishes exactly as they are and add 1 new dish."
    )
    adjust = act(
        kind="adjust_preferences",
        new_preferences=PREFS_A.model_copy(
            update={"max_total_minutes": 15, "calorie_range": CalorieRange.BELOW_400}
        ),
    )
    assert change_text(adjust, PLAN_A) == (
        "Adapt the plan to the new limits: at most 15 minutes in total, "
        "calories per dish below 400 kcal."
    )
    assert change_text(act(kind="other_meals"), PLAN_A) == (
        "Suggest different dishes from: Creamy scrambled eggs with tomato, Garlic bok choy."
    )


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"kind": "different_dish"}, "Choose a dish from your plan."),
        ({"kind": "different_dish", "dish_index": 5}, "Choose a dish from your plan."),
        (
            {"kind": "replace_ingredient", "dish_index": 0, "ingredient_name": "beef"},
            "Choose an ingredient of that dish.",
        ),
        ({"kind": "explain_step", "dish_index": 0, "step_index": 9}, "Choose a step of that dish."),
        ({"kind": "change_dish_count", "new_dish_count": 2}, "Choose a different number"),
        ({"kind": "change_dish_count", "new_dish_count": 1}, "Choose 1 dish to remove."),
        (
            {"kind": "change_dish_count", "new_dish_count": 1, "drop_dish_indexes": [0, 1]},
            "Choose 1 dish to remove.",
        ),
        ({"kind": "adjust_preferences"}, "Choose the new time"),
    ],
)
def test_validate_rejects(fields: dict[str, object], message: str) -> None:
    error = validate_action(act(**fields), PLAN_A)
    assert error is not None and error.startswith(message)


def test_new_preferences() -> None:
    assert new_preferences(act(kind="change_dish_count", new_dish_count=3), PREFS_A).dish_count == 3
    assert new_preferences(act(kind="other_meals"), PREFS_A) == PREFS_A


def test_additional_items_example() -> None:
    items = additional_items(PLAN_A)
    assert [(d.dish_index, [i.name for i in d.pantry], d.to_buy) for d in items] == [
        (0, ["oil"], []),
        (1, ["oil"], []),
    ]


@given(checked_plans(), st.data())
def test_tp_u4_1_drop_keeps_others(p: MealPlan, data: st.DataObject) -> None:
    n = len(p.dishes)
    drops = data.draw(st.lists(st.integers(0, n - 1), unique=True, max_size=n - 1))
    result, _ = apply_totals(drop_dishes(p, drops))
    kept = [d for i, d in enumerate(p.dishes) if i not in drops]
    assert result.dishes == kept
    assert result.total_kcal == sum(d.kcal or 0 for d in result.dishes)
    assert not result.is_plan_b and result.changes_from_request == []


@given(checked_plans())
def test_tp_u4_2_additional_items(p: MealPlan) -> None:
    items = additional_items(p)
    assert [d.dish_index for d in items] == list(range(len(p.dishes)))
    for d, dish in zip(items, p.dishes, strict=True):
        assert d.to_buy == [i for i in dish.ingredients if i.source == "additional"]
        assert d.pantry == [i for i in dish.ingredients if i.source == "assumed_pantry"]


@given(checked_plans().flatmap(lambda p: st.tuples(st.just(p), actions_for(p))))
def test_tp_u4_6_change_text(pa: tuple[MealPlan, FollowUpAction]) -> None:
    p, a = pa
    assert validate_action(a, p) is None
    text = change_text(a, p)
    assert 0 < len(text) <= 500
