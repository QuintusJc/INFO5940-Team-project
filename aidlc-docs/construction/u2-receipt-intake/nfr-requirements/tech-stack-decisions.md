# U2 Receipt Intake - Tech Stack Decisions

**Stage**: CONSTRUCTION - NFR Requirements (minimal) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15

## 1. Dependencies

**No new dependencies.** U2 uses what U1 already declared:

| Need | Package (installed) | Use |
|---|---|---|
| Image checks, EXIF removal, resizing | `pillow` (13.0.0) | `Image.open`, `ImageOps.exif_transpose`, `thumbnail`, JPEG re-encode; `Image.MAX_IMAGE_PIXELS` plus an explicit 40 MP check |
| Vision call | `anthropic` via `AnthropicLLMClient` (U1) | `vision_json(prompt, image, ReceiptExtractionSchema)` |
| Schemas | `pydantic` v2 | `ReceiptExtractionSchema`, `ExpectedReceipt` (tests) |
| Review table | `streamlit` (1.68.0) `st.data_editor` with list-of-dict data | Returned in the same type, so the UI does not import pandas directly |
| Property tests | `hypothesis` (dev) | TP-U2-1 to TP-U2-10 |

## 2. Settings

None new. The live test uses the normal `ANTHROPIC_API_KEY` and `RECEIPTCHEF_MODEL` from `.env`.

## 3. Test Layout

Flat `tests/` with a `test_u2_` prefix (U2-D13): `test_u2_image_prep.py`, `test_u2_ingredients.py`, `test_u2_prompts.py`, `test_u2_extraction_service.py`, `test_u2_receipt_fixtures.py`, `test_u2_generator_page.py`, `test_u2_receipts_live.py` (live only). Scoring helper and `ExpectedReceipt` in `tests/receipt_scoring.py`.
