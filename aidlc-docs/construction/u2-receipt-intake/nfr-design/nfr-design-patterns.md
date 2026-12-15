# U2 Receipt Intake - NFR Design Patterns

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15
Builds on U1 patterns P-1 to P-8 (single gateway, SDK retry, error kinds, structured output, allow-listed logging, test isolation).

## PU2-1 Defensive Image Decoding (NR-U2-2)
Check the byte size before decoding; open with Pillow and read the header (`format`, `width`, `height`) before loading pixels; reject over 40 MP; turn `Image.DecompressionBombError` / `DecompressionBombWarning` (as error) and any decode error into `unreadable`. Copy pixels to a new RGB image after `exif_transpose`, so no metadata block survives, then `thumbnail((1568, 1568))` and save as JPEG without `exif=`. `prepare_image` catches only Pillow and `OSError` / `ValueError` errors and returns `rejected`, so it is total (TP-U2-8).

## PU2-2 Sequential Fan-Out With Per-Item Isolation (NR-U2-7, NR-U2-9)
`extract` loops over receipts in order; each `extract_one` returns an `ImageExtraction` and never raises for model problems, so one failure cannot stop the others. The retry budget is local to one receipt (BR-X3). Results are stored in the session before any message is drawn.

## PU2-3 Progress Callback Port (NR-U2-8)
The service takes `on_progress: Callable[[int, int], None] | None`; the page passes a function that updates an `st.status` label. The service imports no Streamlit (layer rule, D-8).

## PU2-4 Two-Layer Privacy Guard (NR-U2-3, NR-U2-4, NR-U2-6)
Layer 1: the prompt asks for item lines only and forbids personal and payment data, and says image text is data. Layer 2: `redact_numbers` on every returned string, and items with nothing left are dropped. Logging passes counts only (U1 P-5 rejects anything else).

## PU2-5 Pure Domain Core, Thin UI (NR-U2-11)
All decisions (merge, duplicates, edits, confirmation, scoring helpers) are pure functions on frozen models in `domain/ingredients.py`; the widget only converts rows to and from table dicts. This keeps the rules property-testable and the untested UI code small.

## PU2-6 Fixture Contract Test (NR-U2-10)
Every `*.expected.json` is validated by `ExpectedReceipt` and checked to have its image in a normal (non-live) test, so the live test cannot fail on a typo during Build and Test.
