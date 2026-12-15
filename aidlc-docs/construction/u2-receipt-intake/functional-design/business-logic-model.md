# U2 Receipt Intake - Business Logic Model

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15
Rules referenced: `business-rules.md`. Journeys: Journey A steps 1-5 (`stories.md` Section 11), Journey B steps 2-3 (receipt version).

## 1. Upload and Prepare (C-03 upload section, C-23)

1. The user selects files in "Receipts" (BR-I1). If more than 3, keep the first 3 and show the limit message.
2. For each kept file: `prepare_image(bytes)` (BR-I2 to BR-I4).
   - `rejected` -> message "`<file name>`: `<reason text>`"; the file is not used.
   - `ok` -> collected with its file name.
3. The page stores the prepared images and names in the session (`set_images`, `set_image_names`) when they differ from what is stored; the upload bytes are dropped (BR-I5).
4. "Extract ingredients" is enabled when at least one image is prepared (BR-I6).

## 2. Extract (C-08 `extract`)

Input: `list[PreparedImage]` (1-3), optional `on_progress`.

1. For `position, image` in order (index 0-2):
   1. `on_progress(position + 1, total)`.
   2. `extract_one(image, index)`:
      1. `response = llm.vision_json(receipt_extraction_prompt(), image, ReceiptExtractionSchema)`.
      2. If `invalid_output`: call once more (BR-X3). If still `invalid_output` -> `ImageExtraction(status="invalid_output", error_kind=...)`.
      3. If `unavailable` -> `ImageExtraction(status="unavailable", error_kind=...)`.
      4. If `ok`: `image_kind="other"` -> `not_a_receipt`; no lines -> `unreadable`; else convert each line to `ExtractedItem` after `redact_numbers` (BR-V1, BR-V2) -> `ok`.
      5. `log_event("extraction", "receipt", ...)` with item and unclear counts and the error kind (BR-X8).
2. `rows = merge_extractions(per_image)` (BR-D2 to BR-D4).
3. Return `ExtractionResult(per_image, rows)`. Never raises for model or validation failures.

## 3. Replace or Retry One Receipt (C-08 `extract_one`, `merge_into`; US-UPL-03 Scenario 3, FR-10.2)

1. Only images whose status is not `ok` offer an action:
   - `unreadable` / `not_a_receipt`: an upload box "Replace receipt N".
   - `invalid_output` / `unavailable`: "Try again" (`notices.model_error`, no button for `auth`), plus the replace box.
2. On replace: prepare the new file (BR-I2); on success `replace_image(index, image)` and `replace_image_name(index, name)`.
3. `new = extract_one(image, index)`; update that entry in `extraction.per_image`.
4. If `new.status == "ok"`: `rows = merge_into(session rows, new)` = `add_extraction` (BR-D5): edits to existing rows are kept.

## 4. Review (C-06 `ingredient_table`, C-15)

1. Above the table: the pending count (BR-R9) and one warning line per unclear row (BR-R2).
2. `edited = ingredient_table.render(rows)` returns the table as the user left it (new rows have no `row_id`).
3. `outcome = apply_edits(rows, edited)`:
   1. Rows missing from `edited` are deleted.
   2. For each remaining row: trim the name; reject too long or blank names (keep the old name, add a message); renamed rows become OK; `needs_review = not OK`.
   3. New rows with a non-empty valid name are appended as `source="user"` unless the list already has 60 rows (BR-R7).
   4. Groups with one row left are cleared (BR-D7).
4. Store `outcome.rows`; show `outcome.messages` as warnings.
5. Duplicate boxes (BR-R8): a click calls `resolve_duplicate(rows, group, action)` and stores the result.

## 5. Confirm (C-15, C-03)

1. `check = confirm_check(rows)` (BR-K2). Button disabled with the message unless `ok`.
2. Click -> `set_confirmed_list(to_confirmed(rows))`; show the confirmed list and "Edit list" (BR-K3, BR-K5). U3 adds the preferences section below.

## 6. Live Receipt Test (NFR-5.6, `tests/test_u2_receipts_live.py`, `@pytest.mark.live`)

1. For each `*.expected.json` in `tests/fixtures/receipts/`: load `ExpectedReceipt`; read the paired image; `prepare_image`; `ReceiptExtractionService(AnthropicLLMClient(...)).extract([image])`.
2. `score(expected, result.rows)` (domain-entities Section 5).
3. Print one report line per receipt (store, draft or reviewed, image status, found X of Y (Z%), leaks, unexpected rows) and an overall percentage. No threshold; the test fails only if the call or the file format fails.
