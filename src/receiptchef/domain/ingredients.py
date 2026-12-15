"""Ingredient merging, duplicates, review edits and confirmation (C-15).

Pure functions on frozen models; no I/O. Design:
aidlc-docs/construction/u2-receipt-intake/functional-design/business-rules.md
(BR-V, BR-D, BR-R, BR-K)
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Literal

from pydantic import Field

from receiptchef.domain.models import (
    MAX_LIST_ITEMS,
    MAX_NAME_CHARS,
    ConfirmedIngredientList,
    ExtractedItem,
    FrozenModel,
    IngredientRow,
    ItemStatus,
)
from receiptchef.domain.results import ImageExtraction

REDACTED = "[number removed]"
# BR-V1: masked card numbers (XXXX1234, ****-1234) and runs of 8+ digits (spaces / dashes allowed).
_SENSITIVE_NUMBER = re.compile(r"[Xx*#]{2,}[ -]?\d{4}\d*|\d(?:[ -]?\d){7,}")
_NOT_WORD = re.compile(r"[\W_]+")

EditMessage = Literal["name_too_long", "name_blank", "list_full"]
ConfirmCheck = Literal["ok", "pending_review", "empty", "too_many"]
DuplicateAction = Literal["merge", "keep_both"]


class TableRow(FrozenModel):
    """One row as the user left it in the review table; new rows have no row_id."""

    row_id: str | None = None
    name: str | None = None
    ok: bool = False


class EditOutcome(FrozenModel):
    rows: list[IngredientRow]
    messages: list[EditMessage] = Field(default_factory=list)


class ConfirmationBlockedError(ValueError):
    """`to_confirmed` was called while confirmation is blocked (the page checks first)."""

    def __init__(self, reason: ConfirmCheck) -> None:
        super().__init__(f"confirmation blocked: {reason}")
        self.reason = reason


# --- Text helpers -------------------------------------------------------------------------


def redact_numbers(text: str) -> str:
    """Replace card-like and long account numbers (BR-V1). Idempotent."""
    return _SENSITIVE_NUMBER.sub(REDACTED, text)


def singular(word: str) -> str:
    """Simple English singular for matching (BR-D1; U3-D18 made it public)."""
    if len(word) <= 3:
        return word
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith("oes"):
        return word[:-2]
    if word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def normalize_name(name: str) -> str:
    """Duplicate key (BR-D1): casefold, punctuation to spaces, last word singular."""
    words = _NOT_WORD.sub(" ", name.casefold()).split()
    if words:
        words[-1] = singular(words[-1])
    return " ".join(words)


def _contains(words: list[str], part: list[str]) -> bool:
    n = len(part)
    return n > 0 and any(words[i : i + n] == part for i in range(len(words) - n + 1))


def names_match(a: str, b: str) -> bool:
    """Same ingredient for checks and reference ranking (BR-K5, U3-D18): equal after
    `normalize_name`, or one name's words contain the other's as whole words."""
    wa, wb = normalize_name(a).split(), normalize_name(b).split()
    if not wa or not wb:
        return False
    return wa == wb or _contains(wa, wb) or _contains(wb, wa)


def format_on_receipt(quantity: float | None, unit: str | None) -> str | None:
    """ "On receipt" text (BR-D3): `0.64 lb`, `4`, or None when no quantity was printed."""
    if quantity is None:
        return None
    number = f"{round(quantity, 3):f}".rstrip("0").rstrip(".") or "0"
    unit_text = (unit or "").strip()
    return f"{number} {unit_text}" if unit_text else number


# --- Merging and duplicates -----------------------------------------------------------------


def _next_id(prefix: str, taken: set[str]) -> str:
    n = 1
    while f"{prefix}{n}" in taken:
        n += 1
    taken.add(f"{prefix}{n}")
    return f"{prefix}{n}"


def _rows_for(extraction: ImageExtraction, taken_ids: set[str]) -> list[IngredientRow]:
    """Food and unclear items of one receipt as rows, receipt order (BR-D2)."""
    prefix = f"r{extraction.image_index + 1}-"
    rows: list[IngredientRow] = []
    for item in extraction.items:
        if item.status == ItemStatus.NON_FOOD:
            continue
        rows.append(_row_from_item(item, _next_id(prefix, taken_ids)))
    return rows


def _row_from_item(item: ExtractedItem, row_id: str) -> IngredientRow:
    return IngredientRow(
        row_id=row_id,
        name=item.ingredient_name,
        on_receipt=format_on_receipt(item.quantity, item.unit),
        raw_text=item.raw_text,
        explanation=item.explanation,
        needs_review=item.status == ItemStatus.UNCLEAR,
        source="receipt",
        source_index=item.image_index,
    )


def _group_ids(rows: Iterable[IngredientRow]) -> set[str]:
    return {r.duplicate_group for r in rows if r.duplicate_group is not None}


def merge_extractions(per_image: list[ImageExtraction]) -> list[IngredientRow]:
    """Drop non_food, combine receipts in order, flag duplicates (BR-D2, BR-D4)."""
    taken: set[str] = set()
    rows: list[IngredientRow] = []
    for extraction in sorted(per_image, key=lambda e: e.image_index):
        rows.extend(_rows_for(extraction, taken))
    by_key: dict[str, list[int]] = {}
    for i, row in enumerate(rows):
        by_key.setdefault(normalize_name(row.name), []).append(i)
    group_taken: set[str] = set()
    for positions in by_key.values():  # dicts keep first-appearance order
        if len(positions) < 2:
            continue
        group = _next_id("d", group_taken)
        for i in positions:
            rows[i] = rows[i].model_copy(update={"duplicate_group": group})
    return rows


def add_extraction(rows: list[IngredientRow], extraction: ImageExtraction) -> list[IngredientRow]:
    """Append one replaced / retried receipt without changing existing edits (BR-D5)."""
    taken = {r.row_id for r in rows}
    new_rows = _rows_for(extraction, taken)
    result = [*rows, *new_rows]
    group_taken = _group_ids(result)
    first_new = len(rows)
    handled: set[str] = set()
    for row in new_rows:
        key = normalize_name(row.name)
        if key in handled:
            continue
        handled.add(key)
        same = [i for i, r in enumerate(result) if normalize_name(r.name) == key]
        new_members = [i for i in same if i >= first_new]
        ungrouped_old = [i for i in same if i < first_new and result[i].duplicate_group is None]
        grouped_old = [i for i in same if i < first_new and result[i].duplicate_group is not None]
        if grouped_old:
            group: str | None = result[grouped_old[0]].duplicate_group
        elif len(new_members) + len(ungrouped_old) >= 2:
            group = _next_id("d", group_taken)
        else:
            group = None
        if group is None:
            continue
        for i in [*new_members, *ungrouped_old]:
            result[i] = result[i].model_copy(update={"duplicate_group": group})
    return result


def _clear_single_groups(rows: list[IngredientRow]) -> list[IngredientRow]:
    """A group left with one row is cleared (BR-D7)."""
    counts: dict[str, int] = {}
    for r in rows:
        if r.duplicate_group is not None:
            counts[r.duplicate_group] = counts.get(r.duplicate_group, 0) + 1
    return [
        r.model_copy(update={"duplicate_group": None})
        if r.duplicate_group is not None and counts[r.duplicate_group] < 2
        else r
        for r in rows
    ]


def resolve_duplicate(
    rows: list[IngredientRow], group: str, action: DuplicateAction
) -> list[IngredientRow]:
    """Apply the user's choice for one duplicate group (BR-D6)."""
    members = [r for r in rows if r.duplicate_group == group]
    if not members:
        return list(rows)
    if action == "keep_both":
        return [
            r.model_copy(update={"duplicate_group": None}) if r.duplicate_group == group else r
            for r in rows
        ]
    keep = members[0]
    amounts = [r.on_receipt for r in members if r.on_receipt]
    merged = keep.model_copy(
        update={"duplicate_group": None, "on_receipt": " + ".join(amounts) or None}
    )
    result: list[IngredientRow] = []
    for r in rows:
        if r.row_id == keep.row_id:
            result.append(merged)
        elif r.duplicate_group != group:
            result.append(r)
    return result


# --- Review edits ---------------------------------------------------------------------------


def apply_edits(previous: list[IngredientRow], edited: list[TableRow]) -> EditOutcome:
    """Turn the table as the user left it into rows (BR-R4 to BR-R7, BR-D7)."""
    by_id = {r.row_id: r for r in previous}
    messages: list[EditMessage] = []

    def note(message: EditMessage) -> None:
        if message not in messages:
            messages.append(message)

    kept: list[IngredientRow] = []
    added: list[TableRow] = []
    seen: set[str] = set()
    for t in edited:
        old = by_id.get(t.row_id) if t.row_id is not None else None
        if old is None or old.row_id in seen:
            added.append(t)
            continue
        seen.add(old.row_id)
        name = (t.name or "").strip()
        if not name:
            note("name_blank")
            name = old.name
        elif len(name) > MAX_NAME_CHARS:
            note("name_too_long")
            name = old.name
        renamed = name != old.name
        kept.append(old.model_copy(update={"name": name, "needs_review": not (t.ok or renamed)}))

    taken = {r.row_id for r in previous}
    for t in added:
        name = (t.name or "").strip()
        if not name:
            continue  # a new row with no name yet is ignored (BR-R5)
        if len(name) > MAX_NAME_CHARS:
            note("name_too_long")
            continue
        if len(kept) >= MAX_LIST_ITEMS:
            note("list_full")
            continue
        kept.append(IngredientRow(row_id=_next_id("u", taken), name=name, source="user"))
    return EditOutcome(rows=_clear_single_groups(kept), messages=messages)


# --- Confirmation ---------------------------------------------------------------------------


def pending_review_count(rows: list[IngredientRow]) -> int:
    """Rows that block confirmation: unclear or flagged as duplicate (BR-K1)."""
    return sum(1 for r in rows if r.needs_review or r.duplicate_group is not None)


def confirm_check(rows: list[IngredientRow]) -> ConfirmCheck:
    """Why Confirm is enabled or blocked (BR-K2)."""
    if pending_review_count(rows) > 0:
        return "pending_review"
    if not rows:
        return "empty"
    if len(rows) > MAX_LIST_ITEMS:
        return "too_many"
    return "ok"


def to_confirmed(rows: list[IngredientRow]) -> ConfirmedIngredientList:
    """The confirmed list: row names in table order (BR-K3)."""
    check = confirm_check(rows)
    if check != "ok":
        raise ConfirmationBlockedError(check)
    return ConfirmedIngredientList(items=[r.name for r in rows])
