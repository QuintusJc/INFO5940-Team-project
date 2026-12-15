"""Page switching (C-01 helper; U5-D3, U5-D12).

`app.py` registers this browser session's page objects; `go_to` switches page or returns False
when no page is registered (for example in `AppTest.from_function`).
"""

from __future__ import annotations

from typing import Any

import streamlit as st

_PAGES = "rc_ui_pages"


def register(pages: dict[str, Any]) -> None:
    st.session_state[_PAGES] = dict(pages)


def go_to(name: str) -> bool:
    pages: dict[str, Any] = st.session_state.get(_PAGES, {})
    page = pages.get(name)
    if page is None:
        return False
    st.switch_page(page)
    return True
