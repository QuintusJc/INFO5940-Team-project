"""Reference search (C-19): TP-U3-8, TP-U3-7 (data part), loader and the shipped draft."""

from __future__ import annotations

from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from receiptchef.domain.models import Cuisine
from receiptchef.domain.reference_search import ReferenceData, find_references, overlap
from receiptchef.infra.data_loader import DataFileError, load_reference_recipes
from tests.strategies import ingredient_words, reference_data
from tests.u3_data import REFERENCE


@given(
    st.sampled_from(Cuisine),
    st.lists(ingredient_words(), max_size=5),
    reference_data(),
    st.integers(0, 8),
)
def test_tp_u3_8(cuisine: Cuisine, names: list[str], data: ReferenceData, limit: int) -> None:
    found = find_references(cuisine, names, data, limit)
    assert len(found) <= limit
    if cuisine != Cuisine.NO_PREFERENCE:
        assert all(d.cuisine == cuisine.value for d in found)
    scores = [overlap(d, names) for d in found]
    assert scores == sorted(scores, reverse=True)
    pool = [d for d in data.dishes if cuisine == Cuisine.NO_PREFERENCE or d.cuisine == cuisine]
    left_out = [d for d in pool if d not in found]
    if found and left_out:
        assert max(overlap(d, names) for d in left_out) <= scores[-1]


@given(reference_data())
def test_tp_u3_7_reference_round_trip(data: ReferenceData) -> None:
    assert ReferenceData.model_validate_json(data.model_dump_json()) == data


def test_ranking_example() -> None:
    found = find_references(Cuisine.CHINESE, ["rice", "eggs", "green onions"], REFERENCE, 2)
    assert [d.name for d in found] == ["Egg fried rice", "Tomato and egg stir-fry"]
    any_cuisine = find_references(Cuisine.NO_PREFERENCE, ["limes"], REFERENCE)
    assert any_cuisine[0].name == "Guacamole" and len(any_cuisine) == 5


def test_duplicate_names_rejected() -> None:
    dish = REFERENCE.dishes[0]
    with pytest.raises(ValueError, match="duplicate"):
        ReferenceData(dishes=[dish, dish.model_copy(update={"name": dish.name.upper()})])


def test_shipped_draft_loads() -> None:
    data = load_reference_recipes()
    assert len(data.dishes) == 90
    for cuisine in ("chinese", "italian", "mexican"):
        assert sum(d.cuisine == cuisine for d in data.dishes) == 30


def test_loader_errors(tmp_path: Path) -> None:
    with pytest.raises(DataFileError, match="cannot be read"):
        load_reference_recipes(tmp_path / "missing.json")
