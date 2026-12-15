"""Editable ingredient review table (C-06). Holds no rules: `apply_edits` interprets the result.

Design: U2 frontend-components.md Section 2; business-rules.md BR-R1, U2-D10, U2-D11.
"""

from __future__ import annotations

from typing import Any

import streamlit as st

from receiptchef.domain.ingredients import TableRow
from receiptchef.domain.models import MAX_NAME_CHARS, IngredientRow

NEEDS_REVIEW = "Needs review"
DUPLICATE = "Duplicate - see below"
COLUMNS = ["Name", "OK", "Review", "On receipt", "Receipt text", "Explanation", "Source"]
READ_ONLY = ["Review", "On receipt", "Receipt text", "Explanation", "Source"]


def source_label(row: IngredientRow) -> str:
    """FR-3.8: "Receipt 1" to "Receipt 3" or "Added by you"."""
    if row.source == "user" or row.source_index is None:
        return "Added by you"
    return f"Receipt {row.source_index + 1}"


def review_label(row: IngredientRow) -> str:
    if row.needs_review:
        return NEEDS_REVIEW
    if row.duplicate_group is not None:
        return DUPLICATE
    return ""


def table_data(rows: list[IngredientRow]) -> list[dict[str, Any]]:
    return [
        {
            "row_id": r.row_id,
            "Name": r.name,
            "OK": not r.needs_review,
            "Review": review_label(r),
            "On receipt": r.on_receipt or "",
            "Receipt text": r.raw_text or "",
            "Explanation": r.explanation or "",
            "Source": source_label(r),
        }
        for r in rows
    ]


def render(rows: list[IngredientRow], key: str) -> list[TableRow]:
    """Show the rows; return them as the user left them (new rows have no row_id)."""
    edited = st.data_editor(
        table_data(rows),
        key=key,
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        column_order=COLUMNS,
        disabled=READ_ONLY,
        column_config={
            "row_id": None,
            "Name": st.column_config.TextColumn("Name", max_chars=MAX_NAME_CHARS, required=True),
            "OK": st.column_config.CheckboxColumn(
                "OK", help="Tick when the name is right", default=True
            ),
            "On receipt": st.column_config.TextColumn(
                "On receipt", help="Quantity printed on the receipt (for information only)"
            ),
        },
    )
    return [
        TableRow(row_id=d.get("row_id"), name=d.get("Name"), ok=bool(d.get("OK"))) for d in edited
    ]


def render_read_only(rows: list[IngredientRow]) -> None:
    """The confirmed list, not editable (BR-K5)."""
    st.dataframe(
        [
            {"Name": r.name, "On receipt": r.on_receipt or "", "Source": source_label(r)}
            for r in rows
        ],
        hide_index=True,
        width="stretch",
    )
