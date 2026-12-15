"""Onboarding page (C-02; US-ONB-01, US-ONB-02 Scenario 4)."""

from __future__ import annotations

import streamlit as st

from receiptchef.domain.models import make_preferences
from receiptchef.infra.preferences_store import PreferencesStore
from receiptchef.ui.session import SessionStore
from receiptchef.ui.widgets import dietary_form, notices

CORRUPT_MESSAGE = "Your saved dietary preferences could not be loaded. Please enter them again."
SAVE_FAILED_MESSAGE = "Your preferences could not be saved on this computer."


def render(store: SessionStore, prefs_store: PreferencesStore, corrupt: bool = False) -> None:
    st.title("Welcome to ReceiptChef")
    st.markdown(
        "- **Generator**: upload 1 to 3 grocery receipts and get a meal plan that is checked "
        "against your time, calorie, cuisine and dietary choices.\n"
        "- **Planner**: describe a meal idea and get the dishes and one combined shopping list."
    )
    if corrupt:
        st.warning(CORRUPT_MESSAGE)
    st.subheader("Allergies and dietary restrictions")
    st.write("Every suggestion will respect these. You can change them later in Settings.")
    action = dietary_form.render(store.dietary(), key="onboarding")
    notices.allergen_notice()
    if action is None:
        return
    prefs = make_preferences(action.options, action.other_text, action.action)
    store.set_dietary(prefs)
    try:
        prefs_store.save(prefs)
    except OSError:
        st.error(SAVE_FAILED_MESSAGE)
        store.set_dietary(None)
        return
    st.rerun()
