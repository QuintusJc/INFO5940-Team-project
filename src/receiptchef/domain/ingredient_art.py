"""(Could) Decorative ingredient icons (C-27, BR-P7; adapted from the prototype
`closest_name`, D-15). Icons are decoration only: the name is always shown as text."""

from __future__ import annotations

from pydantic import Field, RootModel

from receiptchef.domain.dietary import text_words
from receiptchef.domain.models import FrozenModel


class IconEntry(FrozenModel):
    file: str = Field(min_length=1, pattern=r"^[a-z0-9-]+\.webp$")
    label: str = Field(min_length=1)
    aliases: list[str] = Field(default_factory=list)


class IconCatalog(RootModel[list[IconEntry]]):
    """The catalog file is a JSON list of entries (U3 domain-entities 4.3)."""

    @property
    def entries(self) -> list[IconEntry]:
        return self.root


def _contains(words: list[str], part: list[str]) -> bool:
    n = len(part)
    return n > 0 and any(words[i : i + n] == part for i in range(len(words) - n + 1))


def match_icon(name: str, catalog: IconCatalog) -> str | None:
    """File of the entry whose label or alias appears as whole words in `name`, longest
    match first (case-insensitive); None means the generic bag icon."""
    words = text_words(name)
    best: tuple[int, str] | None = None
    for entry in catalog.entries:
        for candidate in [entry.label, *entry.aliases]:
            part = text_words(candidate)
            if _contains(words, part) and (best is None or len(part) > best[0]):
                best = (len(part), entry.file)
    return best[1] if best is not None else None
