"""Shopping list view (C-06; U5 BR-L7, FR-9.5 to FR-9.8, FR-9.11 (Could, Q2 A)).

Two columns "To buy" and "Already have" (layout adapted from the prototype grocery tickets,
D-15). Returns the keys the user marked and unmarked in this run; the page stores them.
"""

from __future__ import annotations

import html
import re

import streamlit as st

from receiptchef.domain.ingredient_art import IconCatalog
from receiptchef.domain.models import ShoppingList, ShoppingListItem
from receiptchef.domain.shopping import shopping_key
from receiptchef.ui.widgets import ingredient_icon

APPROXIMATE = "Store units are approximate."
AUTO_NOTE = "From your confirmed ingredient list"
EMPTY = "Nothing here"


def line_text(item: ShoppingListItem) -> str:
    """'name: amount - about <store unit> (approximate)' (FR-9.6, A-6)."""
    text = f"{item.name}: {item.combined_quantity}"
    if item.store_unit_hint:
        text += f" - about {item.store_unit_hint} (approximate)"
    return text


def widget_key(prefix: str, item: ShoppingListItem) -> str:
    return f"{prefix}_" + re.sub(r"\W+", "_", shopping_key(item.name) or item.name.casefold())


def _line(item: ShoppingListItem, catalog: IconCatalog | None) -> None:
    icon = ingredient_icon.icon_html(item.name, catalog) if catalog is not None else ""
    note = f'<br><small style="opacity:0.7">{AUTO_NOTE}</small>' if item.auto_marked else ""
    st.html(f"<div>{icon}{html.escape(line_text(item))}{note}</div>")


def render(sl: ShoppingList, catalog: IconCatalog | None = None) -> tuple[set[str], set[str]]:
    marked: set[str] = set()
    unmarked: set[str] = set()
    to_buy, have = st.columns(2)
    with to_buy:
        st.markdown(f"**To buy ({len(sl.to_buy)})**")
        if not sl.to_buy:
            st.caption(EMPTY)
        for item in sl.to_buy:
            text, button = st.columns([4, 1])
            with text:
                _line(item, catalog)
            if button.button("I have it", key=widget_key("shop_have", item)):  # BR-L6
                marked.add(shopping_key(item.name) or item.name.casefold())
    with have:
        st.markdown(f"**Already have ({len(sl.already_have)})**")
        if not sl.already_have:
            st.caption(EMPTY)
        for item in sl.already_have:
            text, button = st.columns([4, 1])
            with text:
                _line(item, catalog)
            if button.button("Undo", key=widget_key("shop_undo", item)):  # BR-L5, BR-L6
                unmarked.add(shopping_key(item.name) or item.name.casefold())
    st.caption(APPROXIMATE)
    return marked, unmarked
