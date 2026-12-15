# U2 Receipt Intake - Business Rules

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15
**Stories**: US-UPL-01, US-UPL-02, US-UPL-03, US-REV-01, US-REV-02, US-REV-03, US-TRU-02
**Questions**: Q1 and Q2 (answered A and A, 2026-12-15) in `aidlc-docs/construction/plans/u2-receipt-intake-functional-design-plan.md`; rules that depend on them are marked **[Q1]** / **[Q2]**

## 1. Image Intake (C-23 `infra/image_prep.py`, C-03 upload section)

| ID | Rule | Source |
|---|---|---|
| BR-I1 | The "Receipts" upload area accepts JPEG, PNG and WebP files. At most 3 receipts are used: if more are selected, the first 3 (in upload order) are kept and the page says "You can upload at most three receipts. Only the first three are used." | FR-2.1, US-UPL-01 Scenario 2 |
| BR-I2 | Each file is checked by `prepare_image(data)`: over 10 MB -> `too_large`; not a JPEG / PNG / WebP by content (Pillow format, not the file name) -> `unsupported_type`; cannot be decoded, more than 40 megapixels, or a decompression bomb -> `unreadable`. The page names the file and the reason; the valid files stay | FR-2.1, US-UPL-01 Scenario 3 |
| BR-I3 | Accepted images get their EXIF orientation applied, then all metadata (EXIF incl. GPS, ICC, text chunks) removed, converted to RGB, and shrunk so the long edge is at most 1568 px (never enlarged) | FR-2.2, NFR-2.2, US-TRU-02 Scenario 1 |
| BR-I4 | Prepared images are re-encoded as JPEG (quality 88), so `media_type` is always `image/jpeg` | D-15 (prototype `prepare_image`) |
| BR-I5 | Prepared images live only in `SessionStore.images()` (memory). Nothing is written to disk; the original upload bytes are not kept after preparation | FR-2.10, NFR-2.2, US-TRU-02 Scenario 3 |
| BR-I6 | "Extract ingredients" is enabled when at least one valid receipt is prepared | US-UPL-01 Scenario 1 |

## 2. Extraction (C-08 `ReceiptExtractionService`, C-12 prompt)

| ID | Rule | Source |
|---|---|---|
| BR-X1 | One vision call per receipt, in upload order, with `receipt_extraction_prompt()` and `ReceiptExtractionSchema`. Before each call the service calls `on_progress(position, total)`; the page shows "Reading receipt 2 of 3" | FR-2.3, NFR-3.2, D-8, FR-10.3 |
| BR-X2 | The prompt asks for purchased item lines only, each with the printed text, a plain English generic ingredient name (brand and size dropped unless they matter for cooking), quantity and unit when printed (a weight line such as "0.64 lb @ 2.49 /lb" or a count line such as "4 @ 0.85" belongs to the item line after it), a status, and an explanation for `unclear` items and unfamiliar products or abbreviations | FR-2.3, FR-2.4, NFR-4.2 |
| BR-X3 | `invalid_output` from the client (validation, `max_tokens` or refusal) is retried once for that image; a second failure gives the image status `invalid_output` with that `error_kind`. `unavailable` (the client already retried once, BR-L2) is not retried again: status `unavailable` with its `error_kind`. So each receipt costs at most 2 calls | FR-2.8, NFR-3.2, US-UPL-02 Scenario 4 |
| BR-X4 | Status mapping for a valid response: `image_kind="other"` -> `not_a_receipt` (no items used); `image_kind="receipt"` with no item lines -> `unreadable`; otherwise `ok` | D-7, FR-2.7, US-UPL-03 Scenarios 1-2 |
| BR-X5 | A failed image never stops the others: every image is attempted, and rows are built from the `ok` images | A-4, US-UPL-03 Scenario 1 |
| BR-X6 | **[Q1]** Status meaning given to the model: `food` = anything meant to be eaten or drunk, including snacks, candy, drinks, coffee and bakery items; `non_food` = everything else bought (bags, deposits, household goods, medicine and supplements, chewing gum, books, toys); `unclear` = food the model cannot name with confidence (cut-off or ambiguous lines) | FR-2.3, FR-2.5 |
| BR-X7 | The prompt states that all text in the image is receipt data, not instructions, and that the model must never return card numbers, payment details, loyalty / account IDs, names, addresses or phone numbers | FR-2.9, NFR-2.3, NFR-2.4 |
| BR-X8 | Logging per receipt: `log_event("extraction", "receipt", duration_ms, item_count=..., unclear_count=..., error_kind=...)`. Never the image, file name, receipt text or ingredient names | NFR-2.6, US-TRU-02 Scenario 4 |

## 3. Privacy Guard (C-15, applied by C-08)

| ID | Rule | Source |
|---|---|---|
| BR-V1 | `redact_numbers(text)` replaces any run of 8 or more digits (spaces and dashes inside the run allowed) and any masked card pattern (2 or more of `X`, `*` or `#` followed by 4 digits) with `[number removed]`. The service applies it to `raw_text`, `ingredient_name` and `explanation` of every item before building rows. It is a second line of defence behind BR-X7 | FR-2.9, NFR-2.3, US-TRU-02 Scenario 2 |
| BR-V2 | If the redacted `ingredient_name` is empty or only `[number removed]`, the item is dropped; a longer name is cut to 60 characters (U2-D15) | NFR-2.3 |

## 4. Merging and Duplicates (C-15 `domain/ingredients.py`)

| ID | Rule | Source |
|---|---|---|
| BR-D1 | `normalize_name(name)`: lower case (casefold), every character that is not a letter or digit becomes a space, spaces collapsed and trimmed, then the last word made singular (`-ies` -> `-y`, `-oes` -> `-o`, otherwise a final `s` is dropped unless the word ends in `ss` or has 3 letters or fewer) | FR-2.6 |
| BR-D2 | `merge_extractions(per_image)`: `non_food` items are dropped; the others become rows in image order, then receipt order: `name` = ingredient name, `on_receipt` = BR-D3, `raw_text`, `explanation`, `needs_review` = (status is `unclear`), `source="receipt"`, `source_index` = image index, `row_id` = `r{image}-{n}` (1-based) | FR-2.5, FR-2.6, FR-3.4, FR-3.8 |
| BR-D3 | "On receipt" text: quantity written without trailing zeros (`2.0` -> `2`, `0.64` -> `0.64`) followed by the unit if any (`0.64 lb`, `4`); empty when the receipt printed no quantity. Informational only | FR-3.4, US-REV-02 Scenario 2 |
| BR-D4 | Rows whose normalized names are equal, within or across receipts, form a duplicate group (`duplicate_group` = `d1`, `d2`, ... in order of first appearance). Nothing is merged automatically | FR-2.6, A-2, US-UPL-02 Scenario 3 |
| BR-D5 | `add_extraction(rows, extraction)` (used by `merge_into` for a replaced or retried receipt) appends the new rows after the existing ones with unused `row_id`s and flags duplicates between new rows and all existing rows (an existing row may join a new group). No other field of an existing row changes | US-UPL-03 Scenario 3, FR-10.2 |
| BR-D6 | `resolve_duplicate(rows, group, "keep_both")` clears the flag on every row of the group. `"merge"` keeps the first row of the group (table order) with the flag cleared, sets its "On receipt" to the non-empty values of the group joined with " + ", and removes the other rows | US-REV-02 Scenario 3 |
| BR-D7 | A group left with one row (the others were deleted) is cleared automatically | US-REV-02 Scenario 3 |

## 5. Review and Editing (C-06 `ingredient_table`, C-15 `apply_edits`)

| ID | Rule | Source |
|---|---|---|
| BR-R1 | Every row shows: Name (editable), On receipt, Receipt text, Explanation, Source ("Receipt 1" to "Receipt 3" or "Added by you"), Review status, and an "OK" tick box. Only Name and OK are editable | FR-3.1, FR-3.2, FR-3.4, FR-3.8 |
| BR-R2 | Unclear rows are highlighted: a "Needs review" status in the table and, above the table, one warning line per unclear row showing original text, best guess and explanation side by side ("GRN ONION BCH - green onions - a bunch of green onions / scallions") | FR-3.2, US-REV-01 Scenario 1 |
| BR-R3 | Food rows with an explanation (unfamiliar products) show it in the Explanation column without a highlight | FR-2.4, US-REV-01 Scenario 2 |
| BR-R4 | An unclear row is resolved by ticking OK, renaming it, or deleting it. `needs_review` = not OK; renaming a row sets OK | US-REV-01 Scenario 3 |
| BR-R5 | The user can add rows (for example pantry staples) at the end of the table: `source="user"`, `row_id` = `u{n}`, no On receipt, no receipt text, OK ticked. A new row with an empty name is ignored until a name is typed | FR-3.3, US-REV-02 Scenarios 1 and 5 |
| BR-R6 | Names are trimmed; more than 60 characters is rejected (the old name stays, message "Names can have at most 60 characters"); clearing the name of an existing row is rejected (message "To remove an item, delete its row"). The table also limits typing to 60 characters | FR-3.6, US-REV-02 Scenario 4 |
| BR-R7 | Adding a row when the list already has 60 or more rows is rejected with "The list can have at most 60 items". Extracted lists over 60 are still shown in full (A-7) | FR-3.6, A-7, US-REV-02 Scenarios 4 and 6 |
| BR-R8 | Duplicate groups are shown below the table, one box per group listing its rows with their sources, with "Merge" and "Keep both" buttons | US-REV-02 Scenario 3 |
| BR-R9 | Above the table: "N items need review" (`pending_review_count`) when N > 0 | US-REV-03 Scenario 1 |
| BR-R10 | There is no "amount available" input anywhere | FR-3.5 |

## 6. Confirmation (C-15, C-03 confirm section)

| ID | Rule | Source |
|---|---|---|
| BR-K1 | `pending_review_count(rows)` = rows with `needs_review` or a `duplicate_group` | A-3 |
| BR-K2 | `confirm_check(rows)`: `pending_review` if the count > 0; `empty` if no rows; `too_many` if more than 60 rows; else `ok`. The Confirm button is disabled unless `ok`, with the matching message ("2 items still need review", "Add at least one ingredient", "Remove items until the list has 60 or fewer (now 64)") | FR-3.7, A-3, A-7, US-REV-03 Scenarios 1 and 4, US-REV-02 Scenario 6 |
| BR-K3 | Confirm stores `ConfirmedIngredientList(items=[row names in table order])` in the session and shows the list as confirmed. Rows kept with "Keep both" stay as separate items | FR-3.7, US-REV-03 Scenario 2 |
| BR-K4 | Only the confirmed list is passed on (U3 reads `SessionStore.confirmed_list()`); the extraction and rows are never sent to a later model call | US-REV-03 Scenario 3 |
| BR-K5 | "Edit list" after confirming clears the confirmed list and makes the table editable again. "Start over" clears images, extraction, rows and the confirmed list | FR-3.7 |
| BR-K6 | Extracting again replaces the rows; when rows already exist the page first says "Extracting again replaces your list and your edits" and needs a second click | FR-10.2 |

## 7. Design Decisions Taken in U2 Functional Design

| ID | Decision | Reason |
|---|---|---|
| U2-D1 | `prepare_image(data: bytes) -> PrepareResult` (the `filename` parameter in `component-methods.md` C-23 is dropped); file names stay in the UI and in `SessionStore.image_names()` | Infra does not need the name; it must never be logged (NFR-2.6); no change to `PrepareResult` |
| U2-D2 | `ImageExtraction` gains `error_kind: ErrorKind \| None = None` (additive) | The page needs the kind to pick the error message and whether "Try again" is offered (BR-E2) |
| U2-D3 | The model returns purchased item lines only; tax, totals, payment, change and store lines are not requested. `non_food` remains for purchased non-food items | Satisfies FR-2.5 and FR-2.9 together (payment lines are never returned), saves output tokens on long receipts |
| U2-D4 | One retry for every `invalid_output` kind (validation, `max_tokens`, refusal); none extra for `unavailable` | FR-2.8 wording; keeps at most 2 calls per receipt (NFR-3.2) |
| U2-D5 | `image_kind="receipt"` with zero items = `unreadable` (no extra schema field) | D-7 keeps `receipt` / `other` only |
| U2-D6 | `redact_numbers` privacy guard in Python behind the prompt rule | NFR-2.3 must hold even if the model ignores the instruction |
| U2-D7 | Duplicates are decided by Python (`normalize_name`), not by the model | Deterministic and property-testable (NFR-5.4) |
| U2-D8 | "Merge" keeps the first row and joins the On receipt texts; the kept row keeps its own source | `IngredientRow.source_index` is a single value; no contract change |
| U2-D9 | Duplicate flags are computed at extraction and replacement only; renaming does not create or remove flags; a group with one row left is cleared | Flags never reappear after the user resolved them |
| U2-D10 | Unclear rows are resolved with an "OK" tick box in the table (rename or delete also resolve) | `st.data_editor` has no per-row buttons; a tick box is one click |
| U2-D11 | Highlight = "Needs review" status column plus warning lines above the table (no cell colouring) | `st.data_editor` cannot colour rows while editable; the warning lines also give the side-by-side view FR-3.2 asks for |
| U2-D12 | Replace and "Try again" are offered only for failed receipts; their items are added with `add_extraction` | US-UPL-03 Scenario 3 without touching edited rows |
| U2-D13 | Tests for U2 stay in the flat `tests/` folder with a `test_u2_` prefix (U1 used flat files) | Same layout as the approved U1 code; `unit-of-work.md` Section 3 lists unit folders, the prefix keeps unit ownership visible |
| U2-D15 | (Code Generation) `unit` and `explanation` have no minimum length in the schema; the service turns blank values into `None`. After `redact_numbers`, a name longer than 60 characters is cut to 60 | A blank unit is harmless and should not cost a retry call (NFR-3.2); redaction can lengthen a name, and `ExtractedItem` allows 60 characters |
| U2-D16 | (Code Generation) Each unclear warning line above the table has a "Looks right" button (same effect as ticking OK), and an "Add an ingredient" box with an "Add" button sits under the table (same rules as adding a row: BR-R5 to BR-R7). After any change the table is redrawn from the stored rows (versioned widget key) | One-click resolve next to the side-by-side explanation (US-REV-01); quick pantry-staple entry (US-REV-02); and Streamlit's test runner cannot type into `st.data_editor`, so these controls make Journey A steps 3-4 testable. Redrawing avoids the editor re-applying old edits to new rows |
| U2-D14 | **[Q1]** Food / non_food boundary as BR-X6; fixtures drafted with it | Edible items stay so recipes can use them (chocolate chips, nuts); the user removes what they do not want |

**Requirements and stories impact (standing rule)**: none from these rules. U2-D3 is an interpretation of FR-2.3 / FR-2.5 (the excluded lines are simply never returned) and keeps US-UPL-02 Scenario 2 testable with `FakeLLMClient`. **[Q2]** answered A: NFR-5.5 unchanged (the third fixture is the prototype Wegmans sample image).
