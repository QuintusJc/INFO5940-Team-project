"""Receipt fixture format and scoring (U2 domain-entities.md Section 5; NFR-5.5, NFR-5.6).

Test support only: the live test reports these numbers; there is no pass/fail threshold.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from receiptchef.domain.ingredients import normalize_name
from receiptchef.domain.models import IngredientRow

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "receipts"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ExpectedFood(_Strict):
    line: str = Field(min_length=1)
    ingredient: str = Field(min_length=1, max_length=60)
    accept: list[str] = Field(default_factory=list)
    note: str | None = None


class ExpectedReceipt(_Strict):
    format_version: Literal[1]
    image: str = Field(min_length=1)
    store: str = Field(min_length=1)
    description: str
    reviewed_by: str | None = None
    expected_image_kind: Literal["receipt", "other"]
    food: list[ExpectedFood]
    not_in_list: list[str] = Field(default_factory=list)
    notes: str | None = None


class ReceiptScore(_Strict):
    found: int
    total: int
    found_percent: int
    missing: list[str]
    leaks: list[str]
    unexpected: int
    unexpected_names: list[str] = Field(default_factory=list)


def expected_files() -> list[Path]:
    return sorted(FIXTURES.glob("*.expected.json"))


def load_expected(path: Path) -> ExpectedReceipt:
    return ExpectedReceipt.model_validate_json(path.read_text(encoding="utf-8"))


def _words(text: str) -> list[str]:
    return [normalize_name(w) for w in normalize_name(text).split()]


def _contains(haystack: list[str], needle: list[str]) -> bool:
    n = len(needle)
    return n > 0 and any(haystack[i : i + n] == needle for i in range(len(haystack) - n + 1))


def score(expected: ExpectedReceipt, rows: list[IngredientRow]) -> ReceiptScore:
    """Found = each expected item matched to one unused row, preferred term first."""
    row_words = [_words(r.name) for r in rows]
    used: set[int] = set()
    missing: list[str] = []
    for item in expected.food:
        match = None
        for term in [item.ingredient, *item.accept]:
            needle = _words(term)
            match = next(
                (
                    i
                    for i, words in enumerate(row_words)
                    if i not in used and _contains(words, needle)
                ),
                None,
            )
            if match is not None:
                break
        if match is None:
            missing.append(item.line)
        else:
            used.add(match)
    raw = [normalize_name(r.raw_text or "") for r in rows]
    leaks = [line for line in expected.not_in_list if any(normalize_name(line) in t for t in raw)]
    total = len(expected.food)
    found = total - len(missing)
    return ReceiptScore(
        found=found,
        total=total,
        found_percent=round(100 * found / total) if total else 100,
        missing=missing,
        leaks=leaks,
        unexpected=len(rows) - len(used),
        unexpected_names=[r.name for i, r in enumerate(rows) if i not in used],
    )
