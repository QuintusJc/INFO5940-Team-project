"""Receipt fixtures are valid and scoring works (PU2-6, TP-U2-9, NFR-5.5)."""

from __future__ import annotations

from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from receiptchef.domain.models import IngredientRow
from tests.receipt_scoring import (
    FIXTURES,
    ExpectedFood,
    ExpectedReceipt,
    expected_files,
    load_expected,
    score,
)


def test_at_least_two_fixture_pairs_exist() -> None:
    assert len(expected_files()) >= 2


@pytest.mark.parametrize("path", expected_files(), ids=lambda p: p.name)
def test_fixture_file_is_valid_and_has_its_image(path: Path) -> None:
    expected = load_expected(path)
    assert path.name == Path(expected.image).stem + ".expected.json"
    assert (FIXTURES / expected.image).is_file()
    assert expected.food or expected.expected_image_kind == "other"


_short = st.text(alphabet="abcdefghij ", min_size=1, max_size=12).filter(lambda t: t.strip() != "")


@given(
    st.builds(
        ExpectedReceipt,
        format_version=st.just(1),
        image=_short,
        store=_short,
        description=st.text(max_size=20),
        reviewed_by=st.none() | _short,
        expected_image_kind=st.sampled_from(["receipt", "other"]),
        food=st.lists(
            st.builds(
                ExpectedFood,
                line=_short,
                ingredient=_short,
                accept=st.lists(_short, max_size=2),
                note=st.none() | _short,
            ),
            max_size=4,
        ),
        not_in_list=st.lists(_short, max_size=3),
        notes=st.none() | _short,
    )
)
def test_expected_receipt_round_trip(value: ExpectedReceipt) -> None:
    """TP-U2-9 (PBT-02)."""
    assert ExpectedReceipt.model_validate_json(value.model_dump_json()) == value


def _rows(*pairs: tuple[str, str]) -> list[IngredientRow]:
    return [
        IngredientRow(row_id=f"r{i}", name=name, raw_text=raw, source="receipt", source_index=0)
        for i, (raw, name) in enumerate(pairs)
    ]


def _expected(*food: ExpectedFood, not_in_list: tuple[str, ...] = ()) -> ExpectedReceipt:
    return ExpectedReceipt(
        format_version=1,
        image="x.png",
        store="Test",
        description="",
        expected_image_kind="receipt",
        food=list(food),
        not_in_list=list(not_in_list),
    )


def test_score_prefers_specific_terms_and_uses_each_row_once() -> None:
    expected = _expected(
        ExpectedFood(line="CKN TENDERLO", ingredient="chicken tenderloins", accept=["chicken"]),
        ExpectedFood(line="DRUMSTICKS", ingredient="chicken drumsticks", accept=["chicken"]),
        ExpectedFood(line="GRAPE TOM", ingredient="grape tomatoes"),
        ExpectedFood(line="GRAPE TOMATOES", ingredient="grape tomatoes"),
        ExpectedFood(line="SQUASH GREEN", ingredient="zucchini", accept=["green squash"]),
    )
    result = score(
        expected,
        _rows(
            ("DRUMSTICKS", "organic chicken drumsticks"),
            ("CKN TENDERLO", "Chicken Tenderloin"),
            ("GRAPE TOM", "yellow grape tomatoes"),
            ("SQUASH GREEN", "green squash"),
            ("LEMONS", "lemons"),
        ),
    )
    assert (result.found, result.total, result.found_percent) == (4, 5, 80)
    assert result.missing == ["GRAPE TOMATOES"] and result.unexpected == 1
    assert result.unexpected_names == ["lemons"]


def test_score_reports_leaks() -> None:
    expected = _expected(
        ExpectedFood(line="RICE", ingredient="rice"), not_in_list=("TC ACETAMINOPHEN", "TAX")
    )
    result = score(expected, _rows(("RICE", "rice"), ("TC ACETAMINOPHEN", "acetaminophen")))
    assert result.leaks == ["TC ACETAMINOPHEN"] and result.found_percent == 100


def test_drafts_score_full_marks_against_their_own_ingredients() -> None:
    """Sanity check of the drafts: their preferred names find every line."""
    for path in expected_files():
        expected = load_expected(path)
        rows = _rows(*[(f.line, f.ingredient) for f in expected.food])
        assert score(expected, rows).found_percent == 100, path.name
