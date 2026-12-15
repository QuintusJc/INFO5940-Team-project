"""Plan display (C-06; BR-P3 to BR-P7, BR-B5 to BR-B7, BR-T6, U3-D21). The page shows the
error and Try again for `unavailable` results."""

from __future__ import annotations

import html
import re

import streamlit as st

from receiptchef.domain.calories import display_kcal, display_total_kcal
from receiptchef.domain.ingredient_art import IconCatalog
from receiptchef.domain.models import (
    DIETARY_LABELS,
    DietaryOption,
    DietaryPreferences,
    Dish,
    MealPlan,
    RecipeIngredient,
)
from receiptchef.domain.results import PipelineResult
from receiptchef.ui.widgets import ingredient_icon, notices
from receiptchef.ui.widgets.preference_form import CUISINE_LABELS

GROUPS: list[tuple[str, str]] = [
    ("confirmed", "From your list"),
    ("assumed_pantry", "Assumed pantry items (please check)"),
    ("additional", "You'll also need"),
]
PURCHASE_LABELS = {
    "confirmed_only": "Uses your confirmed ingredients",
    "requires_purchases": "Requires additional purchases",
}
PLAN_B_CHOICES = (
    "You can use this Plan B, change your preferences above and create a new plan, "
    "or ask for a change below."
)
HALAL_NOTE = "Use halal-certified meat."
NO_SAFE_PLAN = (
    "We couldn't find a plan that keeps your dietary preferences ({options}). No plan is shown. "
    "Try other choices, or ask in the chat after a plan is shown."
)
NO_PLAN_CHECKS = (
    "We couldn't create a plan that passes our checks. No plan is shown. "
    "Please try again or change your choices."
)
_MD_SPECIAL = re.compile(r"([\\`*_\[\]<>#|~$])")


def md(text: str) -> str:
    """Model text shown as plain text in markdown."""
    return _MD_SPECIAL.sub(r"\\\1", text)


def _options(dietary: DietaryPreferences | None) -> list[str]:
    if dietary is None:
        return []
    return [DIETARY_LABELS[o] for o in DietaryOption if o in dietary.options]


def _ingredient_text(item: RecipeIngredient) -> str:
    return f"{item.name}: {item.quantity}"


def _group(title: str, items: list[RecipeIngredient], catalog: IconCatalog | None) -> None:
    if not items:
        return
    if catalog is None:
        lines = "\n".join(f"- {md(_ingredient_text(i))}" for i in items)
        st.markdown(f"**{title}**\n\n{lines}")
        return
    rows = "".join(
        f"<li>{ingredient_icon.icon_html(i.name, catalog)}{html.escape(_ingredient_text(i))}</li>"
        for i in items
    )
    st.markdown(f"**{title}**")
    st.html(f'<ul style="list-style:none;padding-left:0;margin:0">{rows}</ul>')


def explanation_key(dish_index: int, step_index: int) -> str:
    return f"{dish_index}-{step_index}"


def _steps(index: int, dish: Dish, explanations: dict[str, str]) -> None:
    """Numbered steps; a step explanation is shown under its step (U4 BR-R2)."""
    if not any(explanation_key(index, n) in explanations for n in range(len(dish.steps))):
        steps = "\n".join(f"{n}. {md(step)}" for n, step in enumerate(dish.steps, start=1))
        st.markdown(f"**Steps**\n\n{steps}")
        return
    st.markdown("**Steps**")
    for n, step in enumerate(dish.steps):
        st.markdown(f"{n + 1}\\. {md(step)}")
        text = explanations.get(explanation_key(index, n))
        if text:
            st.info(f"Explanation: {md(text)}")


def _dish_card(
    index: int, dish: Dish, catalog: IconCatalog | None, explanations: dict[str, str]
) -> None:
    with st.container(border=True):
        st.markdown(f"#### {index + 1}. {md(dish.name)}")
        kcal = dish.kcal if dish.kcal is not None else 0
        st.caption(f"{CUISINE_LABELS[dish.cuisine]} · {display_kcal(kcal)}")
        for source, title in GROUPS:
            _group(title, [i for i in dish.ingredients if i.source == source], catalog)
        _steps(index, dish, explanations)


def _summary(plan: MealPlan) -> None:
    lines = [f"About {plan.total_minutes} minutes in total (approximate)"]
    lines += [md(a) for a in plan.time_assumptions]
    lines.append(display_total_kcal(plan.total_kcal or 0))
    st.markdown("\n".join(f"- {line}" for line in lines))


def _plan(
    plan: MealPlan,
    dietary: DietaryPreferences | None,
    catalog: IconCatalog | None,
    explanations: dict[str, str],
) -> None:
    st.caption(PURCHASE_LABELS[plan.purchase_label])
    _summary(plan)
    if dietary is not None and DietaryOption.HALAL in dietary.options:
        st.info(HALAL_NOTE)
    for index, dish in enumerate(plan.dishes):
        _dish_card(index, dish, catalog, explanations)


def render(
    result: PipelineResult,
    dietary: DietaryPreferences | None,
    catalog: IconCatalog | None = None,
    explanations: dict[str, str] | None = None,
) -> None:
    if result.status == "unavailable":
        return
    if result.status == "no_safe_plan" or result.plan is None:
        if any(p.kind == "dietary" for p in result.problems_last_attempt):
            st.error(NO_SAFE_PLAN.format(options=", ".join(_options(dietary)) or "none"))
        else:  # U3-D21
            st.error(NO_PLAN_CHECKS)
        notices.allergen_notice()
        return
    plan = result.plan
    if result.conflict_explanation:
        st.warning(md(result.conflict_explanation))
    if plan.is_plan_b:
        st.markdown("### Plan B")
        if plan.changes_from_request:
            changes = "\n".join(f"- {md(c)}" for c in plan.changes_from_request)
            st.markdown(f"**Changes from your request**\n\n{changes}")
    else:
        st.markdown("### Your plan")
    if result.status == "insufficient_ingredients":  # BR-B5
        st.info(
            "Your list doesn't have enough for a full meal. You'll also need: "
            + md(", ".join(result.missing_ingredients))
            + "."
        )
    _plan(plan, dietary, catalog, explanations or {})
    if result.status == "plan_b":  # BR-B7
        st.markdown(PLAN_B_CHOICES)
    notices.allergen_notice()
    notices.calorie_notice()
