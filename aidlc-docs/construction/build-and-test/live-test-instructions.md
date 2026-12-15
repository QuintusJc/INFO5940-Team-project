# Live Test Instructions (Real Anthropic API)

**Stage**: CONSTRUCTION - Build and Test | **Date**: 2026-12-15

## Purpose

Call the real model once per unit and **report** the results (NFR-5.6: no pass/fail threshold). The tests pass unless the code raises or returns an unknown status; read the printed report to judge quality.

## Prerequisites

- `ANTHROPIC_API_KEY` set in `.env` (the tests read `.env` directly and skip if the key is missing or a placeholder).
- Optional: `RECEIPTCHEF_MODEL` (default `claude-sonnet-5-5`), `RECEIPTCHEF_EFFORT` (default `low`).
- Cost: at most 2 + 6 + 6 + 3 = 17 model calls for a full run (budgets written in each test's docstring).

## Run

```bash
uv run pytest -m live -s -v --durations=0
```

`-s` is needed to see the reports. Run one file with, for example, `uv run pytest -m live -s tests/test_u2_receipts_live.py`.

## The tests

| File | Unit | What it reports |
|---|---|---|
| `tests/test_u2_receipts_live.py` | U2 | Per receipt fixture in `tests/fixtures/receipts/` (an image plus `<name>.expected.json`): status, expected ingredients found / total, payment-detail leaks, unexpected rows, missing items; overall percentage |
| `tests/test_u3_pipeline_live.py` | U3 | Journey A step 6 and Journey B (peanuts, halal, 3 dishes in 15 minutes): status, number of calls, problems found by the checks, dishes, minutes, calories, Plan B |
| `tests/test_u4_followup_live.py` | U4 | Replace cream with milk; explain dish 1 step 3 (on the original plan); chat "just add peanuts anyway" (expect `declined`) |
| `tests/test_u5_planner_live.py` | U5 | Journey D step 1 (vegetarian, 3 dishes, 45 minutes, Mexican): status, calls, dishes, sources, combined shopping list |

## Reading the receipt report

- `found x/y`: expected ingredients matched by name or by an `accept` name in the expected file.
- `leaks`: payment details or loyalty IDs in the output; must always be empty (NFR-2.3).
- `unexpected_rows` and `missing`: a row the model named differently from the expected file appears in both. Check the receipt image before blaming the model; the expected files are AI drafts until `reviewed_by` is filled in.
- Fixture images without an expected file are listed as `SKIP`.

## Adding the third receipt fixture (NFR-5.5)

Put the image in `tests/fixtures/receipts/` (card numbers and loyalty IDs blurred) with a `<same name>.expected.json` in the same format as the two existing files. The live test picks it up automatically; `tests/test_u2_receipt_fixtures.py` checks the expected file's format offline.
