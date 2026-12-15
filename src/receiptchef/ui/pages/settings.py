"""Settings page (C-05; US-ONB-03)."""

from __future__ import annotations

import streamlit as st

from receiptchef.domain.models import DIETARY_LABELS, DietaryPreferences, make_preferences
from receiptchef.infra.preferences_store import PreferencesStore
from receiptchef.ui.session import SessionStore
from receiptchef.ui.session_reset import set_sample_mode
from receiptchef.ui.widgets import dietary_form, notices

OLD_PLAN_NOTE = "Your current plan was made with your previous preferences."
CONFIRM_KEY = "settings_confirm_clear"
SAMPLE_HELP = "Uses a saved example receipt and plan. No AI calls are made."
SAMPLE_CLEARS = "Turning sample mode on or off clears your current receipt, list and plans."


def describe(prefs: DietaryPreferences | None) -> str:
    if prefs is None or prefs.onboarding_state == "skipped":
        return "You skipped this step."
    if prefs.onboarding_state == "none":
        return "You said you have no dietary restrictions."
    parts = [label for option, label in DIETARY_LABELS.items() if option in prefs.options]
    if prefs.other_text:
        parts.append(f"Other: {prefs.other_text}")
    return "Saved preferences: " + ", ".join(parts)


def render(store: SessionStore, prefs_store: PreferencesStore) -> None:
    st.title("Settings")
    st.subheader("Allergies and dietary restrictions")
    current = store.dietary()
    st.write(describe(current))

    action = dietary_form.render(current, key="settings", offer_none_and_skip=False)
    if action is not None:
        prefs = make_preferences(action.options, action.other_text, action.action)
        try:
            prefs_store.save(prefs)
        except OSError:
            st.error("Your preferences could not be saved on this computer.")
        else:
            store.set_dietary(prefs)
            if store.current_result() is not None:
                store.set_preferences_changed(True)  # BR-P9: U3 offers to regenerate
            st.success("Preferences saved.")
    if store.preferences_changed():
        st.info(OLD_PLAN_NOTE)

    st.divider()
    if not st.session_state.get(CONFIRM_KEY):
        if st.button("Clear preferences", key="settings_clear"):
            st.session_state[CONFIRM_KEY] = True
            st.rerun()
    else:
        st.warning("This deletes your saved preferences. You will see the welcome form again.")
        yes, cancel = st.columns(2)
        if yes.button("Yes, delete my preferences", key="settings_clear_yes", type="primary"):
            prefs_store.clear()
            store.set_dietary(None)
            st.session_state[CONFIRM_KEY] = False
            st.rerun()
        if cancel.button("Cancel", key="settings_clear_cancel"):
            st.session_state[CONFIRM_KEY] = False
            st.rerun()
    _sample_section(store)
    notices.allergen_notice()


def _sample_section(store: SessionStore) -> None:
    """(Could) Sample mode toggle (FR-10.5, BR-S2 to BR-S4)."""
    st.divider()
    st.subheader("Sample mode")
    on = store.sample_mode()
    wanted = st.toggle("Sample mode", value=on, key="settings_sample_mode", help=SAMPLE_HELP)
    st.caption(f"{SAMPLE_HELP} {SAMPLE_CLEARS}")
    if wanted != on:
        set_sample_mode(store, wanted)
        st.rerun()
