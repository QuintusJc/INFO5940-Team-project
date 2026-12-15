"""(Could) Ingredient icons (C-27): TP-U3-9 (advisory), US-RES-01 Scenario 4, catalog loader."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from receiptchef.domain.dietary import text_words
from receiptchef.domain.ingredient_art import IconCatalog, match_icon
from receiptchef.infra.data_loader import DataFileError, load_icon_catalog
from receiptchef.ui.widgets.ingredient_icon import icon_html

CATALOG = load_icon_catalog()


@pytest.mark.parametrize(
    ("name", "file"),
    [
        ("Green Onions", "green-onions.webp"),
        ("scallions", "green-onions.webp"),
        ("2 large eggs", "brown-eggs.webp"),
        ("eggplant", None),
        ("light soy sauce", "soy.webp"),
        ("dragon fruit", None),
    ],
)
def test_examples(name: str, file: str | None) -> None:
    assert match_icon(name, CATALOG) == file


@given(st.text(max_size=30) | st.sampled_from(["Rice", "EGGS", "cooked rice", "red apples"]))
def test_tp_u3_9(name: str) -> None:
    file = match_icon(name, CATALOG)
    assert file == match_icon(name.upper(), CATALOG) or name.upper().casefold() != name.casefold()
    if file is not None:
        entry = next(e for e in CATALOG.entries if e.file == file)
        words = " ".join(text_words(name))
        assert any(
            f" {' '.join(text_words(c))} " in f" {words} " for c in [entry.label, *entry.aliases]
        )


def test_icon_html_is_decorative() -> None:
    assert 'alt=""' in icon_html("rice", CATALOG) and "data:image/webp;base64," in icon_html(
        "x", CATALOG
    )


def test_catalog_errors(tmp_path: Path) -> None:
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps([{"file": "nope.webp", "label": "Nope", "aliases": []}]))
    with pytest.raises(DataFileError, match="missing icon"):
        load_icon_catalog(path, tmp_path)
    assert isinstance(CATALOG, IconCatalog) and len(CATALOG.entries) >= 20
