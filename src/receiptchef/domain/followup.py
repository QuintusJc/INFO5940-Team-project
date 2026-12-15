"""Follow-up context and button logic (C-10 domain part; U4 BR-A1 to BR-A9, U4-D1 to U4-D3,
U4-D14). Pure functions: no I/O and no model calls."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from receiptchef.domain.models import (
    MAX_USER_TEXT_CHARS,
    CalorieRange,
    ChatTurn,
    ConfirmedIngredientList,
    DietaryPreferences,
    FollowUpAction,
    FrozenModel,
    MealPlan,
    RecipeIngredient,
    RecipePreferences,
)

CHAT_TURNS_SENT = 6  # U4-D12
CALORIE_WORDS: dict[CalorieRange, str] = {
    CalorieRange.BELOW_400: "below 400 kcal",
    CalorieRange.FROM_400_TO_600: "400 to below 600 kcal",
    CalorieRange.FROM_600_TO_800: "600 to 800 kcal",
    CalorieRange.NO_PREFERENCE: "no preference",
}


class FollowUpContext(FrozenModel):
    plan: MealPlan
    confirmed: ConfirmedIngredientList | None = None
    description: str | None = Field(default=None, max_length=MAX_USER_TEXT_CHARS)
    preferences: RecipePreferences
    dietary: DietaryPreferences
    conversation: list[ChatTurn] = Field(default_factory=list)
    source: Literal["generator", "planner"] = "generator"


class DishAdditional(FrozenModel):
    dish_index: int = Field(ge=0)
    dish_name: str
    to_buy: list[RecipeIngredient] = Field(default_factory=list)
    pantry: list[RecipeIngredient] = Field(default_factory=list)


def _dish_ok(index: int | None, plan: MealPlan) -> bool:
    return index is not None and 0 <= index < len(plan.dishes)


def validate_action(action: FollowUpAction, plan: MealPlan) -> str | None:
    """A plain message when the inputs do not fit the plan, else None (BR-A9)."""
    kind = action.kind
    if kind in {"replace_ingredient", "different_dish", "explain_step"} and not _dish_ok(
        action.dish_index, plan
    ):
        return "Choose a dish from your plan."
    if kind == "replace_ingredient":
        names = [i.name for i in plan.dishes[action.dish_index or 0].ingredients]
        if action.ingredient_name not in names:
            return "Choose an ingredient of that dish."
    if kind == "explain_step":
        steps = plan.dishes[action.dish_index or 0].steps
        if action.step_index is None or not 0 <= action.step_index < len(steps):
            return "Choose a step of that dish."
    if kind == "change_dish_count":
        new, current = action.new_dish_count, len(plan.dishes)
        if new not in (1, 2, 3) or new == current:
            return "Choose a different number of dishes (1, 2 or 3)."
        if new < current:
            drops = action.drop_dish_indexes
            if (
                len(set(drops)) != len(drops)
                or len(drops) != current - new
                or not all(_dish_ok(i, plan) for i in drops)
            ):
                n = current - new
                return f"Choose {n} dish{'es' if n > 1 else ''} to remove."
    if kind == "adjust_preferences" and action.new_preferences is None:
        return "Choose the new time and calorie limits."
    return None


def new_preferences(action: FollowUpAction, prefs: RecipePreferences) -> RecipePreferences:
    """Preferences after the action (U4-D14): new dish count or new time / calorie limits."""
    if action.kind == "change_dish_count" and action.new_dish_count in (1, 2, 3):
        return prefs.model_copy(update={"dish_count": action.new_dish_count})
    if action.kind == "adjust_preferences" and action.new_preferences is not None:
        return prefs.model_copy(
            update={
                "max_total_minutes": action.new_preferences.max_total_minutes,
                "calorie_range": action.new_preferences.calorie_range,
            }
        )
    return prefs


def _dish(plan: MealPlan, index: int | None) -> str:
    i = index or 0
    return f"dish {i + 1} ('{plan.dishes[i].name}')"


def change_text(action: FollowUpAction, plan: MealPlan) -> str:
    """The sentence sent as `PlanRequest.change` (U4-D2; BR-A1 to BR-A5). Call
    `validate_action` first."""
    kind = action.kind
    if kind == "replace_ingredient":
        old = action.ingredient_name or ""
        new = (action.replacement or "").strip()
        target = f"'{new}'" if new else "another ingredient, preferably one from the confirmed list"
        text = (
            f"In {_dish(plan, action.dish_index)}, replace '{old}' with {target}. "
            "Keep everything else the same."
        )
    elif kind == "different_dish":
        text = (
            f"Replace {_dish(plan, action.dish_index)} with a different dish. "
            "Keep the other dishes exactly as they are."
        )
    elif kind == "change_dish_count":
        added = (action.new_dish_count or 0) - len(plan.dishes)
        text = (
            f"Keep the existing dishes exactly as they are and add {added} new "
            f"dish{'es' if added > 1 else ''}."
        )
    elif kind == "adjust_preferences" and action.new_preferences is not None:
        p = action.new_preferences
        text = (
            f"Adapt the plan to the new limits: at most {p.max_total_minutes} minutes in total, "
            f"calories per dish {CALORIE_WORDS[p.calorie_range]}."
        )
    elif kind == "other_meals":
        names = ", ".join(d.name for d in plan.dishes)
        text = f"Suggest different dishes from: {names}."
    else:
        text = "Update the plan as requested."
    return text[:MAX_USER_TEXT_CHARS]


def drop_dishes(plan: MealPlan, indexes: list[int]) -> MealPlan:
    """Remove the chosen dishes, keep the others unchanged and in order (BR-A3). Totals and
    labels are recomputed by the caller (`apply_totals`, checks)."""
    kept = [d for i, d in enumerate(plan.dishes) if i not in set(indexes)]
    return plan.model_copy(
        update={
            "dishes": kept,
            "total_kcal": None,
            "is_plan_b": False,
            "changes_from_request": [],
        }
    )
