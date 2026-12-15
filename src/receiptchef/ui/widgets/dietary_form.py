"""Dietary form shared by Onboarding and Settings (U1-D14; FR-1.2, BR-P1, BR-P4)."""

from __future__ import annotations

from dataclasses import dataclass, field

import streamlit as st

from receiptchef.domain.models import (
    DIETARY_LABELS,
    MAX_OTHER_TEXT_CHARS,
    DietaryOption,
    DietaryPreferences,
    PreferencesAction,
)


@dataclass(frozen=True)
class DietaryFormAction:
    action: PreferencesAction
    options: frozenset[DietaryOption] = field(default_factory=frozenset)
    other_text: str | None = None


def render(
    current: DietaryPreferences | None, key: str, offer_none_and_skip: bool = True
) -> DietaryFormAction | None:
    """Return the clicked action and the entered values, or None when nothing was clicked."""
    selected = current.options if current else frozenset()
    chosen: set[DietaryOption] = set()
    columns = st.columns(2)
    for index, option in enumerate(DietaryOption):
        with columns[index % 2]:
            if st.checkbox(
                DIETARY_LABELS[option], value=option in selected, key=f"{key}_{option.value}"
            ):
                chosen.add(option)
    other = st.text_area(
        "Other restrictions (optional)",
        value=(current.other_text or "") if current else "",
        max_chars=MAX_OTHER_TEXT_CHARS,
        key=f"{key}_other",
    )
    buttons = st.columns(3)
    save_label = "Save" if offer_none_and_skip else "Save changes"
    if buttons[0].button(save_label, key=f"{key}_save", type="primary"):
        return DietaryFormAction("save", frozenset(chosen), other)
    if offer_none_and_skip:
        if buttons[1].button("I have none", key=f"{key}_none"):
            return DietaryFormAction("none")
        if buttons[2].button("Skip", key=f"{key}_skip"):
            return DietaryFormAction("skip")
    return None
