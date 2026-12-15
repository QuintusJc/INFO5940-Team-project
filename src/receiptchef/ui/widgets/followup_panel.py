"""Follow-up panel (C-06; U4 frontend-components Section 2, BR-U1 to BR-U3, FR-8.1 to FR-8.3).

Reused by the Planner page in U5. Returns what the user asked for; the page runs it.
"""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from receiptchef.domain.models import (
    MAX_NAME_CHARS,
    MAX_USER_TEXT_CHARS,
    CalorieRange,
    ChatTurn,
    FollowUpAction,
    MealPlan,
    RecipePreferences,
)
from receiptchef.ui.widgets.preference_form import CALORIE_LABELS, MINUTES


@dataclass(frozen=True)
class ChatText:
    text: str


@dataclass(frozen=True)
class GoBack:
    pass


PanelInput = FollowUpAction | ChatText | GoBack

BUTTONS: list[tuple[str, str]] = [  # FR-8.1 order
    ("replace_ingredient", "Replace an ingredient"),
    ("different_dish", "Suggest a different dish"),
    ("change_dish_count", "Change the number of dishes"),
    ("adjust_preferences", "Adjust time or calories"),
    ("explain_step", "Explain a step"),
    ("other_meals", "Other meals with these ingredients"),
    ("identify_additional", "What else do I need to buy?"),
]
BUTTON_KEYS = {
    "replace_ingredient": "fup_replace",
    "different_dish": "fup_different",
    "change_dish_count": "fup_count",
    "adjust_preferences": "fup_adjust",
    "explain_step": "fup_explain",
    "other_meals": "fup_other",
    "identify_additional": "fup_additional",
}
IMMEDIATE = {"other_meals", "identify_additional"}
OPEN_KEY = "rc_ui_fup_open"
CHAT_VERSION = "rc_ui_fup_chat_version"


def _dish_label(plan: MealPlan) -> dict[int, str]:
    return {i: f"{i + 1}. {d.name}" for i, d in enumerate(plan.dishes)}


def _choose_dish(plan: MealPlan) -> int:
    labels = _dish_label(plan)
    chosen: int | None = st.selectbox(
        "Dish", list(labels), format_func=lambda i: labels[i], key="fup_dish"
    )
    return chosen if chosen is not None else 0


def _inputs(kind: str, plan: MealPlan, prefs: RecipePreferences) -> FollowUpAction | None:
    """Structured inputs for the open action (FR-8.2); returns the action on Send."""
    fields: dict[str, object] = {"kind": kind}
    if kind == "replace_ingredient":
        dish = _choose_dish(plan)
        names = [i.name for i in plan.dishes[dish].ingredients]
        fields["dish_index"] = dish
        fields["ingredient_name"] = st.selectbox("Ingredient", names, key="fup_ingredient")
        replacement = st.text_input(
            "Replace with (optional)",
            max_chars=MAX_NAME_CHARS,
            key="fup_replacement",
            help="Leave empty to let the app choose, preferring your confirmed ingredients.",
        )
        fields["replacement"] = replacement.strip() or None
    elif kind == "different_dish":
        fields["dish_index"] = _choose_dish(plan)
    elif kind == "change_dish_count":
        current = len(plan.dishes)
        options = [n for n in (1, 2, 3) if n != current]
        new = st.radio("Number of dishes", options, horizontal=True, key="fup_new_count")
        fields["new_dish_count"] = new
        if new is not None and new < current:
            n = current - new
            labels = _dish_label(plan)
            fields["drop_dish_indexes"] = st.multiselect(
                f"Choose {n} dish{'es' if n > 1 else ''} to remove",
                list(labels),
                format_func=lambda i: labels[i],
                max_selections=n,
                key="fup_drop",
            )
    elif kind == "adjust_preferences":
        minutes = st.radio(
            "Maximum total time",
            MINUTES,
            index=MINUTES.index(prefs.max_total_minutes),
            format_func=lambda m: f"{m} minutes",
            horizontal=True,
            key="fup_minutes",
        )
        calories = st.radio(
            "Calories per dish",
            list(CalorieRange),
            index=list(CalorieRange).index(prefs.calorie_range),
            format_func=lambda c: CALORIE_LABELS[c],
            horizontal=True,
            key="fup_calories",
        )
        fields["new_preferences"] = prefs.model_copy(
            update={
                "max_total_minutes": minutes or prefs.max_total_minutes,
                "calorie_range": calories or prefs.calorie_range,
            }
        )
    elif kind == "explain_step":
        steps = [(d, s) for d, dish in enumerate(plan.dishes) for s in range(len(dish.steps))]
        chosen = st.selectbox(
            "Step",
            steps,
            format_func=lambda ds: f"Dish {ds[0] + 1} - Step {ds[1] + 1}",
            key="fup_step",
        )
        dish, step = chosen if chosen is not None else (0, 0)
        fields["dish_index"], fields["step_index"] = dish, step
    if st.button("Send", key="fup_send", type="primary"):
        return FollowUpAction.model_validate(fields)
    return None


def _conversation(turns: list[ChatTurn]) -> None:
    for turn in turns:
        with st.chat_message(turn.role):
            st.markdown(turn.text.replace("<", "&lt;"))


def render(
    plan: MealPlan,
    prefs: RecipePreferences,
    conversation: list[ChatTurn],
    can_go_back: bool,
) -> PanelInput | None:
    """Buttons, the open action's inputs, conversation and chat (BR-U1 to BR-U3)."""
    clicked: PanelInput | None = None
    rows = [BUTTONS[:4], BUTTONS[4:]]
    for row in rows:
        columns = st.columns(len(row))
        for column, (kind, label) in zip(columns, row, strict=True):
            if column.button(label, key=BUTTON_KEYS[kind], use_container_width=True):
                if kind in IMMEDIATE:
                    clicked = FollowUpAction.model_validate({"kind": kind})
                    st.session_state[OPEN_KEY] = None
                else:
                    st.session_state[OPEN_KEY] = kind
    if can_go_back and st.button("Back to the previous plan", key="fup_previous"):
        clicked = GoBack()
    open_kind: str | None = st.session_state.get(OPEN_KEY)
    if clicked is None and open_kind is not None:
        with st.container(border=True):
            clicked = _inputs(open_kind, plan, prefs)

    st.markdown("**Ask about your plan**")
    _conversation(conversation)
    version: int = st.session_state.get(CHAT_VERSION, 0)
    text = st.text_area(
        "Your question or change",
        max_chars=MAX_USER_TEXT_CHARS,
        key=f"fup_chat_input_{version}",
        placeholder="For example: Can I make dish 2 the night before?",
    )
    if st.button("Send message", key="fup_chat_send") and clicked is None:
        if text.strip():
            st.session_state[CHAT_VERSION] = version + 1
            clicked = ChatText(text.strip())
    return clicked
