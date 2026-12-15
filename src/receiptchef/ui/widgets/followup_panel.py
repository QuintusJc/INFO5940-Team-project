"""Follow-up panel (C-06; U4 frontend-components Section 2, BR-U1 to BR-U3, FR-8.1 to FR-8.3).

Reused by the Planner page (U5) with `key_prefix="planner_fup"`; the Generator keeps "fup".
Returns what the user asked for; the page runs it.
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
BUTTON_KEYS = {  # key suffixes; the full key is f"{key_prefix}_{suffix}"
    "replace_ingredient": "replace",
    "different_dish": "different",
    "change_dish_count": "count",
    "adjust_preferences": "adjust",
    "explain_step": "explain",
    "other_meals": "other",
    "identify_additional": "additional",
}
IMMEDIATE = {"other_meals", "identify_additional"}
SAMPLE_ALLOWED = {"identify_additional"}  # no model call (BR-S12)
SAMPLE_NOTE = (
    'In sample mode only "What else do I need to buy?" and "Make a shopping list" work, '
    "because the other actions need the AI service."
)


def open_key(p: str) -> str:
    return f"rc_ui_{p}_open"


def chat_version_key(p: str) -> str:
    return f"rc_ui_{p}_chat_version"


def _dish_label(plan: MealPlan) -> dict[int, str]:
    return {i: f"{i + 1}. {d.name}" for i, d in enumerate(plan.dishes)}


def _choose_dish(plan: MealPlan, p: str) -> int:
    labels = _dish_label(plan)
    chosen: int | None = st.selectbox(
        "Dish", list(labels), format_func=lambda i: labels[i], key=f"{p}_dish"
    )
    return chosen if chosen is not None else 0


def _inputs(kind: str, plan: MealPlan, prefs: RecipePreferences, p: str) -> FollowUpAction | None:
    """Structured inputs for the open action (FR-8.2); returns the action on Send."""
    fields: dict[str, object] = {"kind": kind}
    if kind == "replace_ingredient":
        dish = _choose_dish(plan, p)
        names = [i.name for i in plan.dishes[dish].ingredients]
        fields["dish_index"] = dish
        fields["ingredient_name"] = st.selectbox("Ingredient", names, key=f"{p}_ingredient")
        replacement = st.text_input(
            "Replace with (optional)",
            max_chars=MAX_NAME_CHARS,
            key=f"{p}_replacement",
            help="Leave empty to let the app choose, preferring your confirmed ingredients.",
        )
        fields["replacement"] = replacement.strip() or None
    elif kind == "different_dish":
        fields["dish_index"] = _choose_dish(plan, p)
    elif kind == "change_dish_count":
        current = len(plan.dishes)
        options = [n for n in (1, 2, 3) if n != current]
        new = st.radio("Number of dishes", options, horizontal=True, key=f"{p}_new_count")
        fields["new_dish_count"] = new
        if new is not None and new < current:
            n = current - new
            labels = _dish_label(plan)
            fields["drop_dish_indexes"] = st.multiselect(
                f"Choose {n} dish{'es' if n > 1 else ''} to remove",
                list(labels),
                format_func=lambda i: labels[i],
                max_selections=n,
                key=f"{p}_drop",
            )
    elif kind == "adjust_preferences":
        minutes = st.radio(
            "Maximum total time",
            MINUTES,
            index=MINUTES.index(prefs.max_total_minutes),
            format_func=lambda m: f"{m} minutes",
            horizontal=True,
            key=f"{p}_minutes",
        )
        calories = st.radio(
            "Calories per dish",
            list(CalorieRange),
            index=list(CalorieRange).index(prefs.calorie_range),
            format_func=lambda c: CALORIE_LABELS[c],
            horizontal=True,
            key=f"{p}_calories",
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
            key=f"{p}_step",
        )
        dish, step = chosen if chosen is not None else (0, 0)
        fields["dish_index"], fields["step_index"] = dish, step
    if st.button("Send", key=f"{p}_send", type="primary"):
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
    key_prefix: str = "fup",
    sample_mode: bool = False,
) -> PanelInput | None:
    """Buttons, the open action's inputs, conversation and chat (BR-U1 to BR-U3)."""
    p = key_prefix
    clicked: PanelInput | None = None
    if sample_mode:
        st.caption(SAMPLE_NOTE)
    rows = [BUTTONS[:4], BUTTONS[4:]]
    for row in rows:
        columns = st.columns(len(row))
        for column, (kind, label) in zip(columns, row, strict=True):
            off = sample_mode and kind not in SAMPLE_ALLOWED
            key = f"{p}_{BUTTON_KEYS[kind]}"
            if column.button(label, key=key, use_container_width=True, disabled=off):
                if kind in IMMEDIATE:
                    clicked = FollowUpAction.model_validate({"kind": kind})
                    st.session_state[open_key(p)] = None
                else:
                    st.session_state[open_key(p)] = kind
    if can_go_back and st.button("Back to the previous plan", key=f"{p}_previous"):
        clicked = GoBack()
    open_kind: str | None = st.session_state.get(open_key(p))
    if sample_mode and open_kind not in SAMPLE_ALLOWED:
        open_kind = None
    if clicked is None and open_kind is not None:
        with st.container(border=True):
            clicked = _inputs(open_kind, plan, prefs, p)

    st.markdown("**Ask about your plan**")
    _conversation(conversation)
    version: int = st.session_state.get(chat_version_key(p), 0)
    text = st.text_area(
        "Your question or change",
        max_chars=MAX_USER_TEXT_CHARS,
        key=f"{p}_chat_input_{version}",
        placeholder="For example: Can I make dish 2 the night before?",
        disabled=sample_mode,
    )
    send = st.button("Send message", key=f"{p}_chat_send", disabled=sample_mode)
    if send and clicked is None:
        if text.strip():
            st.session_state[chat_version_key(p)] = version + 1
            clicked = ChatText(text.strip())
    return clicked
