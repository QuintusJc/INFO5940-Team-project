"""Generator page placeholder (U1-D11). U2 replaces the body."""

from __future__ import annotations

import streamlit as st

from receiptchef.services.registry import Services
from receiptchef.ui.session import SessionStore


def render(store: SessionStore, services: Services) -> None:
    st.title("Generator")
    st.write("This part of ReceiptChef is being built.")
