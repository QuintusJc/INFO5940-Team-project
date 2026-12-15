"""(Could) Small decorative ingredient icon (C-27, BR-P7). The name is always shown as text."""

from __future__ import annotations

import base64
from functools import cache

from receiptchef.domain.ingredient_art import IconCatalog, match_icon
from receiptchef.infra.data_loader import ASSETS_DIR, ICON_DIR

BAG_FILE = "bag.webp"


@cache
def _data_uri(file: str) -> str:
    path = ASSETS_DIR / BAG_FILE if file == BAG_FILE else ICON_DIR / file
    return "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def icon_html(name: str, catalog: IconCatalog) -> str:
    """`<img alt="">` for the matched icon or the bag icon (images read once)."""
    file = match_icon(name, catalog) or BAG_FILE
    return (
        f'<img src="{_data_uri(file)}" alt="" width="24" height="24" '
        'style="vertical-align:middle;margin-right:6px">'
    )
