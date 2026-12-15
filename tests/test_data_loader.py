"""Generic data loader (C-25)."""

from __future__ import annotations

from pathlib import Path

import pytest

from receiptchef.domain.models import RecipePreferences
from receiptchef.infra.data_loader import DataFileError, load_json_model


def test_loads_valid_file(tmp_path: Path) -> None:
    path = tmp_path / "r.json"
    path.write_text(
        '{"dish_count": 2, "max_total_minutes": 30, "calorie_range": "no_preference",'
        ' "cuisine": "italian"}'
    )
    assert load_json_model(path, RecipePreferences).dish_count == 2


@pytest.mark.parametrize("content", [None, "{", '{"dish_count": 9}'])
def test_errors_are_typed(tmp_path: Path, content: str | None) -> None:
    path = tmp_path / "r.json"
    if content is not None:
        path.write_text(content)
    with pytest.raises(DataFileError) as info:
        load_json_model(path, RecipePreferences)
    assert info.value.path == path
