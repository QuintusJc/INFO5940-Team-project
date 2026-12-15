"""U2 domain tests: merging, duplicates, edits, confirmation, redaction (C-15).

Properties TP-U2-1 to TP-U2-7 and TP-U2-10 (domain-entities.md Section 7).
"""

from __future__ import annotations

import re

import pytest
from hypothesis import given
from hypothesis import strategies as st

from receiptchef.domain.ingredients import (
    REDACTED,
    ConfirmationBlockedError,
    TableRow,
    add_extraction,
    apply_edits,
    confirm_check,
    format_on_receipt,
    merge_extractions,
    normalize_name,
    pending_review_count,
    redact_numbers,
    resolve_duplicate,
    to_confirmed,
)
from receiptchef.domain.models import ExtractedItem, IngredientRow, ItemStatus
from receiptchef.domain.results import ImageExtraction
from tests import strategies as s

_LONG_DIGITS = re.compile(r"\d(?:[ -]?\d){7,}")
_MASKED = re.compile(r"[Xx*#]{2,}[ -]?\d{4}")
_FIELDS_KEPT = (
    "row_id", "name", "on_receipt", "raw_text", "explanation", "needs_review", "source",
    "source_index",
)  # fmt: skip


def item(
    index: int, name: str, status: str = "food", raw: str = "LINE", **kw: object
) -> ExtractedItem:
    return ExtractedItem(
        image_index=index, raw_text=raw, ingredient_name=name, status=ItemStatus(status), **kw
    )


def ok(index: int, *items: ExtractedItem) -> ImageExtraction:
    return ImageExtraction(image_index=index, status="ok", items=list(items))


def row(row_id: str, name: str, **kw: object) -> IngredientRow:
    fields: dict[str, object] = {"source": "receipt", "source_index": 0, **kw}
    return IngredientRow(row_id=row_id, name=name, **fields)  # type: ignore[arg-type]


# --- TP-U2-1 / TP-U2-2: merge -----------------------------------------------------------------


@given(s.image_extractions())
def test_merge_keeps_every_food_item_once_in_order(per_image: list[ImageExtraction]) -> None:
    """TP-U2-1."""
    rows = merge_extractions(per_image)
    expected = [
        it
        for e in sorted(per_image, key=lambda e: e.image_index)
        for it in e.items
        if it.status != ItemStatus.NON_FOOD
    ]
    assert len(rows) == len(expected)
    assert len({r.row_id for r in rows}) == len(rows)
    for r, it in zip(rows, expected, strict=True):
        assert (r.name, r.raw_text, r.source, r.source_index) == (
            it.ingredient_name,
            it.raw_text,
            "receipt",
            it.image_index,
        )


@given(s.image_extractions())
def test_merge_review_and_duplicate_flags(per_image: list[ImageExtraction]) -> None:
    """TP-U2-2."""
    rows = merge_extractions(per_image)
    items = [
        it
        for e in sorted(per_image, key=lambda e: e.image_index)
        for it in e.items
        if it.status != ItemStatus.NON_FOOD
    ]
    for r, it in zip(rows, items, strict=True):
        assert r.needs_review == (it.status == ItemStatus.UNCLEAR)
    for a in rows:
        same = [b for b in rows if normalize_name(b.name) == normalize_name(a.name)]
        if len(same) >= 2:
            assert a.duplicate_group is not None
            assert all(b.duplicate_group == a.duplicate_group for b in same)
            others = [b for b in rows if b.duplicate_group == a.duplicate_group]
            assert others == same
        else:
            assert a.duplicate_group is None


def test_merge_example_eggs_on_two_receipts() -> None:
    """US-UPL-02 Scenarios 2 and 3 (Journey A step 2)."""
    rows = merge_extractions(
        [
            ok(0, item(0, "Eggs", raw="LG EGGS"), item(0, "bag", "non_food", raw="BAG FEE")),
            ok(1, item(1, "green onions", "unclear", raw="GRN ONION BCH", explanation="scallions")),
            ok(2, item(2, "eggs", raw="WBO LG BRN EGG", quantity=12.0)),
        ]
    )
    assert [r.name for r in rows] == ["Eggs", "green onions", "eggs"]
    assert [r.row_id for r in rows] == ["r1-1", "r2-1", "r3-1"]
    assert rows[0].duplicate_group == rows[2].duplicate_group == "d1"
    assert rows[1].needs_review and rows[1].duplicate_group is None
    assert rows[2].on_receipt == "12"


def test_failed_receipts_add_no_rows() -> None:
    rows = merge_extractions([ImageExtraction(image_index=0, status="unreadable", items=[])])
    assert rows == []


# --- TP-U2-3: add_extraction ------------------------------------------------------------------


@given(s.review_rows(), s.items_for_image(1))
def test_add_extraction_never_changes_existing_rows(
    rows: list[IngredientRow], items: list[ExtractedItem]
) -> None:
    """TP-U2-3."""
    result = add_extraction(rows, ok(1, *items))
    assert len({r.row_id for r in result}) == len(result)
    for before, after in zip(rows, result[: len(rows)], strict=True):
        for field in _FIELDS_KEPT:
            assert getattr(before, field) == getattr(after, field)
    new_count = sum(1 for it in items if it.status != ItemStatus.NON_FOOD)
    assert len(result) == len(rows) + new_count


def test_add_extraction_flags_new_duplicate_with_existing_row() -> None:
    """US-UPL-03 Scenario 3: replacement items join the list; edits are kept."""
    existing = [
        row("r1-1", "Eggs (edited)"),
        row("r1-2", "milk"),
        row("u1", "rice", source="user", source_index=None),
    ]
    result = add_extraction(existing, ok(1, item(1, "Milk"), item(1, "garlic")))
    assert [r.name for r in result] == ["Eggs (edited)", "milk", "rice", "Milk", "garlic"]
    assert result[1].duplicate_group == result[3].duplicate_group is not None
    assert result[4].duplicate_group is None and result[3].row_id == "r2-1"


def test_add_extraction_joins_existing_group() -> None:
    existing = [row("a", "milk", duplicate_group="d1"), row("b", "milk", duplicate_group="d1")]
    result = add_extraction(existing, ok(2, item(2, "milk")))
    assert [r.duplicate_group for r in result] == ["d1", "d1", "d1"]


# --- TP-U2-4: resolve_duplicate ---------------------------------------------------------------


@given(
    s.review_rows(), st.sampled_from(["d1", "d2", "d9"]), st.sampled_from(["merge", "keep_both"])
)
def test_resolve_duplicate(rows: list[IngredientRow], group: str, action: str) -> None:
    """TP-U2-4."""
    result = resolve_duplicate(rows, group, action)  # type: ignore[arg-type]
    members = [r for r in rows if r.duplicate_group == group]
    outside = [r for r in rows if r.duplicate_group != group]
    assert [r for r in result if r.row_id in {o.row_id for o in outside}] == outside
    assert all(r.duplicate_group != group for r in result)
    if action == "keep_both" or not members:
        assert len(result) == len(rows)
    else:
        assert len(result) == len(outside) + 1


def test_merge_joins_amounts_and_keeps_first_row() -> None:
    rows = [
        row("a", "eggs", on_receipt="12", duplicate_group="d1"),
        row("b", "rice"),
        row("c", "Eggs", on_receipt="6", duplicate_group="d1", source_index=2),
    ]
    result = resolve_duplicate(rows, "d1", "merge")
    assert [r.row_id for r in result] == ["a", "b"]
    assert result[0].on_receipt == "12 + 6" and result[0].duplicate_group is None


# --- TP-U2-5: confirmation --------------------------------------------------------------------


@given(s.review_rows(max_size=70))
def test_confirm_check_matches_rules(rows: list[IngredientRow]) -> None:
    """TP-U2-5."""
    expected_ok = pending_review_count(rows) == 0 and 1 <= len(rows) <= 60
    assert (confirm_check(rows) == "ok") == expected_ok
    if expected_ok:
        assert to_confirmed(rows).items == [r.name for r in rows]
    else:
        with pytest.raises(ConfirmationBlockedError):
            to_confirmed(rows)


def test_confirm_blocked_reasons() -> None:
    """US-REV-03 Scenarios 1 and 4; US-REV-02 Scenario 6."""
    assert confirm_check([]) == "empty"
    assert confirm_check([row("a", "x", needs_review=True)]) == "pending_review"
    assert confirm_check([row(f"r{i}", f"item {i}") for i in range(61)]) == "too_many"
    assert pending_review_count([row("a", "x", duplicate_group="d1"), row("b", "y")]) == 1


# --- TP-U2-6: apply_edits ---------------------------------------------------------------------


@given(s.review_rows(max_size=65).flatmap(lambda p: st.tuples(st.just(p), s.table_edits(p))))
def test_apply_edits_limits(pair: tuple[list[IngredientRow], list[TableRow]]) -> None:
    """TP-U2-6."""
    previous, edited = pair
    outcome = apply_edits(previous, edited)
    assert all(1 <= len(r.name) <= 60 for r in outcome.rows)
    assert len(outcome.rows) <= max(60, len(previous))
    assert len({r.row_id for r in outcome.rows}) == len(outcome.rows)


def test_apply_edits_actions() -> None:
    """US-REV-01 Scenario 3, US-REV-02 Scenarios 1 and 4."""
    previous = [
        row("a", "green onions", needs_review=True),
        row("b", "pastry", needs_review=True),
        row("c", "milk", duplicate_group="d1"),
        row("d", "milk", duplicate_group="d1"),
        row("e", "eggs"),
    ]
    edited = [
        TableRow(row_id="a", name="green onions", ok=True),  # confirmed
        TableRow(row_id="b", name="danish pastry", ok=False),  # renamed -> resolved
        TableRow(row_id="c", name="milk", ok=True),  # "d" deleted -> group cleared
        TableRow(row_id="e", name="  ", ok=True),  # blank -> rejected
        TableRow(row_id=None, name="soy sauce", ok=False),
        TableRow(row_id=None, name=None, ok=False),  # empty new row ignored
        TableRow(row_id=None, name="z" * 61, ok=False),
    ]
    out = apply_edits(previous, edited)
    assert [(r.row_id, r.name, r.needs_review, r.duplicate_group) for r in out.rows] == [
        ("a", "green onions", False, None),
        ("b", "danish pastry", False, None),
        ("c", "milk", False, None),
        ("e", "eggs", False, None),
        ("u1", "soy sauce", False, None),
    ]
    assert out.rows[-1].source == "user" and out.rows[-1].on_receipt is None
    assert out.messages == ["name_blank", "name_too_long"]


def test_apply_edits_rejects_61st_item() -> None:
    previous = [row(f"r{i}", f"item {i}") for i in range(60)]
    edited = [TableRow(row_id=r.row_id, name=r.name, ok=True) for r in previous]
    out = apply_edits(previous, [*edited, TableRow(name="rice")])
    assert len(out.rows) == 60 and out.messages == ["list_full"]


# --- TP-U2-7: redaction -----------------------------------------------------------------------


@given(
    st.text() | st.from_regex(r"[A-Z ]{0,5}[X*#]{0,6}[ -]?[0-9 -]{0,24}[A-Z ]{0,5}", fullmatch=True)
)
def test_redact_numbers(text: str) -> None:
    """TP-U2-7."""
    out = redact_numbers(text)
    assert not _LONG_DIGITS.search(out) and not _MASKED.search(out)
    assert redact_numbers(out) == out


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("VISA XXXXXXXXXXXX1234", f"VISA {REDACTED}"),
        ("CARD ****-4321", f"CARD {REDACTED}"),
        ("SHOPPERS CLUB 4400 1234 5678", f"SHOPPERS CLUB {REDACTED}"),
        ("(267) 677-0700", "(267) 677-0700"),
        ("2 LB 0.64 @ 2.49", "2 LB 0.64 @ 2.49"),
    ],
)
def test_redact_examples(text: str, expected: str) -> None:
    assert redact_numbers(text) == expected


# --- TP-U2-10 and small helpers ---------------------------------------------------------------


@given(
    s.pooled_names()
    | st.text(alphabet="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ -',/&0123456789")
)
def test_normalize_name_idempotent_and_case_insensitive(name: str) -> None:
    """TP-U2-10 (advisory)."""
    key = normalize_name(name)
    assert normalize_name(key) == key
    assert normalize_name(name.upper()) == key


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("Eggs", "egg"),
        ("Green Onions", "green-onion"),
        ("tomatoes", "Tomato"),
        ("berries", "berry"),
    ],
)
def test_normalize_name_matches_variants(a: str, b: str) -> None:
    assert normalize_name(a) == normalize_name(b)


def test_normalize_keeps_short_and_ss_words() -> None:
    assert normalize_name("gas") == "gas" and normalize_name("Swiss") == "swiss"


@pytest.mark.parametrize(
    ("quantity", "unit", "text"),
    [
        (None, "lb", None),
        (2.0, "lb", "2 lb"),
        (0.64, "lb", "0.64 lb"),
        (4, None, "4"),
        (0.0, " ", "0"),
    ],
)
def test_format_on_receipt(quantity: float | None, unit: str | None, text: str | None) -> None:
    """BR-D3, US-REV-02 Scenario 2."""
    assert format_on_receipt(quantity, unit) == text
