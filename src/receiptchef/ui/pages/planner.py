"""Planner page (C-04; replaces the U1 placeholder).

U5 design: aidlc-docs/construction/u5-planner/functional-design/ (frontend-components.md
Section 1, business-logic-model.md Sections 1-2; BR-N, BR-L, BR-F1p to BR-F3p, BR-E1p, BR-E2p,
U5-D1 to U5-D12).
"""

from __future__ import annotations

import streamlit as st

from receiptchef.domain.models import (
    MAX_USER_TEXT_CHARS,
    DietaryPreferences,
    MealPlan,
    RecipePreferences,
    ShoppingList,
)
from receiptchef.services.registry import Services
from receiptchef.ui.plan_slot import PlanSlot
from receiptchef.ui.session import SessionStore
from receiptchef.ui.widgets import (
    followup_section,
    notices,
    plan_view,
    preference_form,
    shopping_list_view,
)

FROM_GENERATOR = "These dishes come from your Generator plan."
DESCRIBE_HELP = "For example: a vegetarian Mexican dinner for two, nothing too spicy."
ACCEPT_HINT = "Happy with these dishes? Use them to make a shopping list."
SAMPLE_NOTE = (
    "Describing a meal needs the AI service. In sample mode, use Make a shopping list "
    "on the Generator page."
)


def _slot(store: SessionStore) -> PlanSlot:
    return PlanSlot(store, "planner")


def render(store: SessionStore, services: Services) -> None:
    st.title("Planner")
    slot = _slot(store)
    if store.planner_from_generator() and slot.current_result() is not None:
        st.info(FROM_GENERATOR)
    _describe_section(store, services)
    _plan_section(store, services)
    current = slot.current_result()
    plan = current.plan if current is not None else None
    sl = _shopping_list(store, services, plan) if plan is not None else None
    have = [i.name for i in sl.already_have] if sl is not None else []
    followup_section.Section(  # BR-F1p to BR-F3p
        slot,
        services,
        store.dietary(),
        services.planner.followup_confirmed(store.planner_confirmed(), have),
        description=store.planner_description(),
        source="planner",
        key_prefix="planner_fup",
        sample_mode=store.sample_mode(),
    ).render("3. Change or ask about your dishes")
    if sl is not None and store.planner_accepted():
        _shopping_section(store, services, sl)


# --- 1. Describe -------------------------------------------------------------------------------


def _propose(store: SessionStore, services: Services, text: str, prefs: RecipePreferences) -> None:
    """Business logic model Section 1 (BR-N2, BR-N3, U5-D11)."""
    slot = _slot(store)
    store.set_planner_description(text)
    slot.set_recipe_preferences(prefs)
    dietary = store.dietary() or DietaryPreferences(onboarding_state="none")
    with st.status(followup_section.FIRST_CALL) as status:

        def on_progress(call: int, total: int) -> None:
            status.update(label=followup_section.progress_label(call, total))

        result = services.planner.propose(text, prefs, dietary, on_progress=on_progress)
        status.update(label="Finished", state="complete")
    slot.push(result)
    store.set_planner_confirmed(store.confirmed_list())
    store.set_planner_accepted(False)
    store.set_planner_from_generator(False)
    st.rerun()


def _describe_section(store: SessionStore, services: Services) -> None:
    st.subheader("1. Describe what you want")
    sample = store.sample_mode()
    if sample:  # BR-S13
        st.caption(SAMPLE_NOTE)
    text = st.text_area(
        "What would you like to eat?",
        value=store.planner_description() or "",
        max_chars=MAX_USER_TEXT_CHARS,
        key="planner_description_input",
        placeholder=DESCRIBE_HELP,
        disabled=sample,
    )
    dietary = store.dietary()
    chosen = preference_form.render(  # BR-N1
        _slot(store).recipe_preferences(),
        free_text=bool(dietary and dietary.other_text),
        key_prefix="planner_pref",
        submit_label="Suggest dishes",
        disabled=sample or not text.strip(),
    )
    if not sample and not text.strip():
        st.caption("Describe what you want to eat to get dish suggestions.")
    if chosen is not None and text.strip() and not sample:
        _propose(store, services, text.strip(), chosen)


# --- 2. Your dishes ----------------------------------------------------------------------------


def _plan_section(store: SessionStore, services: Services) -> None:
    slot = _slot(store)
    current = slot.current_result()
    if current is None:
        return
    st.subheader("2. Your dishes")
    if current.status == "unavailable":  # BR-E1p
        text, prefs = store.planner_description(), slot.recipe_preferences()
        retry = notices.model_error(current.error_kind, key="planner_retry")
        if retry and text and prefs is not None:
            _propose(store, services, text, prefs)
        return
    plan_view.render(current, store.dietary(), services.icons, slot.explanations())
    if current.plan is not None and not store.planner_accepted():  # BR-N4
        st.caption(ACCEPT_HINT)
        if st.button("Use these dishes", key="planner_accept", type="primary"):
            store.set_planner_accepted(True)
            st.rerun()


# --- 4. Shopping list --------------------------------------------------------------------------


def _shopping_list(store: SessionStore, services: Services, plan: MealPlan) -> ShoppingList:
    return services.planner.shopping_list(  # BR-L1: derived every time
        plan, store.planner_confirmed(), store.planner_marks(), store.planner_unmarked()
    )


def _shopping_section(store: SessionStore, services: Services, sl: ShoppingList) -> None:
    st.subheader("4. Shopping list")
    marked, unmarked = shopping_list_view.render(sl, services.icons)
    if not marked and not unmarked:
        return
    marks, undone = store.planner_marks(), store.planner_unmarked()
    store.set_planner_marks((marks | marked) - unmarked)  # BR-L6
    store.set_planner_unmarked((undone | unmarked) - marked)
    st.rerun()
