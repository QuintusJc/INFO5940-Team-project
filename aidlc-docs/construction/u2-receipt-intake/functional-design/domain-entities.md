# U2 Receipt Intake - Domain Entities

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15
**Builds on**: U1 shared contracts (`domain/models.py`, `domain/results.py`), `component-methods.md` C-06, C-08, C-12, C-15, C-23
**Decisions**: U2-D1 to U2-D14 in `business-rules.md` Section 7

## 1. Shared Contracts U2 Uses (created by U1, unchanged unless noted)

| Entity | Fields used by U2 | Notes |
|---|---|---|
| `PreparedImage` | `data`, `media_type` | Prepared receipt image, memory only. U2 always produces `image/jpeg` (BR-I4) |
| `PrepareResult` | `status`, `image`, `reason` | Unchanged. The file name stays in the UI (U2-D1) |
| `ExtractedItem` | all | One purchased line after schema validation. `image_index` 0-2 (shown as "Receipt 1-3") |
| `IngredientRow` | all | One row of the review table. `source="receipt"` rows have `source_index`; `source="user"` rows do not |
| `ImageExtraction` | `image_index`, `status`, `items`; **new** `error_kind` | **[U2] additive field** `error_kind: ErrorKind \| None = None` (U2-D2, shared-contract note in Section 6) |
| `ExtractionResult` | `per_image`, `rows` | `rows` = the merged table at extraction time |
| `ConfirmedIngredientList` | `items` | Output of U2 for U3-U5; unchanged contract |
| `LLMResponse[ReceiptExtractionSchema]` | all | Returned by `LLMClient.vision_json` |

## 2. Extraction Schema (C-12, `services/prompts.py`)

The model fills this schema for one receipt image. It starts from the prototype `Receipt` / `ReceiptLine` (D-15) and adds the fields FR-2.3 and FR-2.4 need.

```python
class ReceiptLineSchema(BaseModel):            # extra="forbid"
    raw_text: str            # 1-120 chars, the item line as printed
    ingredient_name: str     # 1-60 chars, plain English generic name
    quantity: float | None   # >= 0; count or weight when printed
    unit: str | None         # at most 20 chars, e.g. "lb", "oz"; None for a count (blank -> None, U2-D15)
    status: Literal["food", "unclear", "non_food"]
    explanation: str | None  # at most 200 chars; for "unclear" and unfamiliar food (blank -> None, U2-D15)

class ReceiptExtractionSchema(BaseModel):      # extra="forbid"
    image_kind: Literal["receipt", "other"]    # D-7 (reduced)
    items: list[ReceiptLineSchema]             # 0-100 lines
```

- Field limits are enforced by Pydantic when the client validates the response (BR-L3); a violation is `invalid_output` / `validation` and triggers the one retry (BR-X3).
- The schema returns **purchased item lines only** (U2-D3). Tax, totals, payment, change, store details and loyalty lines are never requested, so they are never returned (FR-2.5, FR-2.9).
- Conversion to `ExtractedItem` happens in the service (C-08), which also applies the privacy redaction (BR-V1).

## 3. U2 Domain Types (`domain/ingredients.py`)

| Type | Fields | Purpose |
|---|---|---|
| `TableRow` (frozen model) | `row_id: str \| None`, `name: str \| None`, `ok: bool` | One row as the user left it in the table (new rows have no `row_id`); input to `apply_edits` |
| `EditMessage` | `Literal["name_too_long", "name_blank", "list_full"]` | Why an edit was rejected (US-REV-02 Scenario 4) |
| `EditOutcome` (frozen model) | `rows: list[IngredientRow]`, `messages: list[EditMessage]` | Result of applying the table edits |
| `ConfirmCheck` | `Literal["ok", "pending_review", "empty", "too_many"]` | Why Confirm is enabled or blocked (US-REV-03, A-7) |
| `ConfirmationBlockedError` (exception) | `reason: ConfirmCheck` | Raised by `to_confirmed` if called while blocked (programming error; the page checks first) |

## 4. Session State Added by U2 (C-07, shared-file rule)

| Method | Value | Notes |
|---|---|---|
| `image_names()` / `set_image_names(names)` | `list[str]` | File names of the prepared receipts, same order as `images()`; shown in messages only (U2-D1) |
| `replace_image_name(index, name)` | - | Used with `replace_image` when a failed receipt is replaced |

Existing U1 methods used: `images` / `set_images` / `replace_image`, `extraction` / `set_extraction`, `rows` / `set_rows`, `confirmed_list` / `set_confirmed_list`.

## 5. Receipt Fixture Format (NFR-5.5, NFR-5.6) - `tests/fixtures/receipts/<image-stem>.expected.json`

Each receipt image in `tests/fixtures/receipts/` is paired with one JSON file named after the image (`wegmans-candy-short.png` -> `wegmans-candy-short.expected.json`). The live test (NFR-5.6) reads only pairs; an image without a JSON file is skipped with a message.

```json
{
  "format_version": 1,
  "image": "wegmans-candy-short.png",
  "store": "Wegmans",
  "description": "What the receipt shows (free text)",
  "reviewed_by": null,
  "expected_image_kind": "receipt",
  "food": [
    {"line": "MC CHILI SEAS MIX", "ingredient": "chili seasoning", "accept": ["chili mix"], "note": "optional"}
  ],
  "not_in_list": ["TAX", "BALANCE"],
  "notes": "optional free text"
}
```

| Field | Rule |
|---|---|
| `format_version` | Always `1` |
| `image` | File name of the paired image, in the same folder |
| `store` | Store name (NFR-5.5 store coverage) |
| `reviewed_by` | `null` while AI-drafted; the team member who checked it writes their name. The live report labels unreviewed files "draft" |
| `expected_image_kind` | `"receipt"`, or `"other"` for a not-a-receipt fixture (US-UPL-03 Scenario 2) |
| `food` | Every food line that is visible on the image, in receipt order. `line` = text as printed; `ingredient` = the preferred plain name; `accept` = other names that also count (may be empty); `note` optional |
| `not_in_list` | Printed lines that must not become rows (non-food items, tax, totals, payment). Used to report leaks |
| `notes` | Optional |

The test model `ExpectedReceipt` (Pydantic, `tests/receipt_scoring.py`, `extra="forbid"`) validates every file in a unit test, so a typo in a fixture fails the normal test run, not only the live run.

**Scoring (report only, no threshold, NFR-5.6)** - `score(expected, rows) -> ReceiptScore`:
1. Normalize names with `normalize_name` (BR-D1) and compare word by word.
2. For each expected food item, in order, try the terms `[ingredient, *accept]` in order; the item is **found** at the first unused row whose normalized name contains the normalized term as whole words. Each row can match one expected item only.
3. `found_percent = round(100 * found / len(food))`.
4. **Leaks**: `not_in_list` lines that match a row's raw text (normalized, prefix match).
5. **Unexpected rows**: rows that matched no expected item (count only; may be items above a crop or model mistakes).

## 6. Shared-Contract Note (Q4 A rule)

| Change | Kind | Affected units | Agreement |
|---|---|---|---|
| `ImageExtraction.error_kind: ErrorKind \| None = None` | Additive optional field on a U1 model | None (only U2 and the later U1 Could slot read `ImageExtraction`) | U1 owner (Shuyi) approves at U2 Gate 1 |
| `SessionStore.image_names` / `set_image_names` / `replace_image_name` | New methods on a U1 file | None | Same |

No existing field changes; U3-U5 contracts (`ConfirmedIngredientList`) are unchanged.

## 7. Testable Properties (PBT-01)

| ID | Property | Kind | Component | Rule |
|---|---|---|---|---|
| TP-U2-1 | For any list of `ImageExtraction`s, `merge_extractions` returns no row from a `non_food` item, and every `food` / `unclear` item appears in exactly one row, in image then receipt order, with `source="receipt"` and `source_index == image_index` | Invariant | C-15 | PBT-03 |
| TP-U2-2 | For any merged row: `needs_review` is true exactly when its item was `unclear`; rows share a `duplicate_group` exactly when their normalized names are equal and at least 2 rows have that name | Invariant | C-15 | PBT-03 |
| TP-U2-3 | For any rows and new extraction, `add_extraction` keeps every existing row's `row_id`, `name`, `on_receipt`, `raw_text`, `explanation`, `needs_review`, `source` and `source_index` unchanged (edits are never lost); all `row_id`s stay unique | Invariant | C-15 | PBT-03 |
| TP-U2-4 | For any rows and group, `resolve_duplicate(..., "keep_both")` keeps the row count and clears the group; `"merge"` leaves exactly one row of the group; rows outside the group are unchanged | Invariant | C-15 | PBT-03 |
| TP-U2-5 | For any rows, `confirm_check(rows) == "ok"` exactly when `pending_review_count(rows) == 0` and `1 <= len(rows) <= 60`; when it is `ok`, `to_confirmed` returns the row names in table order | Invariant | C-15 | PBT-03 |
| TP-U2-6 | For any previous and edited rows, `apply_edits` returns only names of 1-60 characters, never more rows than `max(60, len(previous))`, and unique `row_id`s | Invariant | C-15 | PBT-03 |
| TP-U2-7 | For any string, `redact_numbers` output contains no run of 8 or more digits and no masked card pattern; applying it twice gives the same result as once | Invariant + idempotence | C-15 | PBT-03 (PBT-04 advisory) |
| TP-U2-8 | For any bytes, `prepare_image` never raises; an `ok` result is JPEG, has a long edge of at most 1568 px and no EXIF block | Invariant (total function) | C-23 | PBT-03 |
| TP-U2-9 | For any valid `ReceiptExtractionSchema`, `model_validate_json(m.model_dump_json()) == m`; same for `ExpectedReceipt` | Round-trip | C-12, tests | PBT-02 |
| TP-U2-10 | For any name, `normalize_name` is idempotent and case-insensitive (`normalize_name(n.upper()) == normalize_name(n)`) | Idempotence | C-15 | PBT-04 (advisory) |

Example-based tests cover the rest: service retry and status mapping, progress callback, prompt content, format of the "On receipt" text, fixture scoring, and the UI flow (`AppTest`). Generators are added to `tests/strategies.py` (PBT-07): `receipt_lines()`, `receipt_extractions()`, `image_extractions()`, `review_rows()` (unique ids, realistic duplicate names drawn from a small name pool so duplicates actually occur), `image_bytes()` (valid small images with and without EXIF plus random bytes).
