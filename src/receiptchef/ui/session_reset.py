"""(Could) Clear the user's work when sample mode is turned on or off (BR-S3, S-D4).

Removes every ReceiptChef session key except the dietary preferences, the sample flag and the
registered pages; widget version counters are increased instead of removed, so uploaders,
tables and chat boxes come back empty.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any, cast

import streamlit as st

from receiptchef.infra.logging_setup import log_event
from receiptchef.ui.session import SessionStore

KEEP = frozenset({"rc_dietary", "rc_sample_mode", "rc_ui_pages"})
WIDGETS = ("planner_description_input",)  # widget values that would bring old text back


def clear_work(state: MutableMapping[str, Any] | None = None) -> None:
    target = state if state is not None else cast(MutableMapping[str, Any], st.session_state)
    for key in [k for k in list(target.keys()) if k.startswith("rc_") and k not in KEEP]:
        value = target[key]
        if key.endswith("_version") and isinstance(value, int):
            target[key] = value + 1
        else:
            del target[key]
    for key in WIDGETS:
        target.pop(key, None)


def set_sample_mode(store: SessionStore, on: bool) -> None:
    """Turn sample mode on or off; both directions clear the work (BR-S3, BR-S15)."""
    clear_work()
    store.set_sample_mode(on)
    log_event("app", "sample_mode_on" if on else "sample_mode_off", 0)
