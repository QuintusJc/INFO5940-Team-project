"""Standard notices, progress and error display (C-06; BR-E1, BR-E2, BR-E6)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import streamlit as st

from receiptchef.domain.models import ErrorKind

ALLERGEN_NOTICE = (
    "ReceiptChef cannot guarantee that recipes are free of allergens and does not give "
    "medical advice. Always check ingredient labels."
)
CALORIE_NOTICE = "Calories are approximate estimates."
SAMPLE_LABEL = "Sample - saved example data"

_UNREACHABLE = "We couldn't reach the AI service. Your work is saved. Please try again."
ERROR_MESSAGES: dict[ErrorKind, str] = {
    "network": _UNREACHABLE,
    "timeout": _UNREACHABLE,
    "server": _UNREACHABLE,
    "api_error": _UNREACHABLE,
    "rate_limit": "The AI service is busy right now. Wait a moment, then try again.",
    "auth": (
        "The API key was not accepted. Check `ANTHROPIC_API_KEY` in your `.env` file, "
        "then restart the app."
    ),
    "validation": "The AI service returned an answer we couldn't use. Please try again.",
    "max_tokens": "The AI service returned an answer we couldn't use. Please try again.",
    "refusal": "The AI service returned an answer we couldn't use. Please try again.",
    "sample_mode": "This action needs the AI service and is not available in sample mode.",
}
NO_RETRY: frozenset[ErrorKind] = frozenset({"auth", "sample_mode"})


def allergen_notice() -> None:
    st.caption(ALLERGEN_NOTICE)


def calorie_notice() -> None:
    st.caption(CALORIE_NOTICE)


@contextmanager
def progress(label: str) -> Iterator[None]:
    """Show a spinner with a plain-language label while a model call runs (FR-10.3)."""
    with st.spinner(label):
        yield


def model_error(error_kind: ErrorKind | None, key: str = "model_error_retry") -> bool:
    """Show a friendly error; return True when the user clicked "Try again" (FR-10.1)."""
    kind: ErrorKind = error_kind or "api_error"
    st.error(ERROR_MESSAGES[kind])
    if kind in NO_RETRY:
        return False
    return st.button("Try again", key=key, type="primary")


def sample_banner() -> None:
    """(Could) Label on every page while sample mode is on (FR-10.5, BR-S14)."""
    st.info(SAMPLE_LABEL, icon=":material/science:")
