# U2 Receipt Intake - Frontend Components

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15

## 1. Component Hierarchy

```text
Generator page (ui/pages/generator.py, C-03; U2 replaces the U1 placeholder)
+-- banner (U1)
+-- Section 1 "Upload receipts"
|   +-- file uploader "Receipts"              key: receipt_upload
|   +-- rejection messages (per file)
|   +-- button "Extract ingredients"          key: extract_button
|   +-- button "Start over"                   key: start_over_button
+-- progress status "Reading receipt N of M"   (st.status, updated by on_progress)
+-- per-receipt problems (failed receipts only)
|   +-- message naming "Receipt N (file name)"
|   +-- "Try again" (notices.model_error)     key: retry_receipt_{N}
|   +-- uploader "Replace receipt N"          key: replace_receipt_{N}
+-- Section 2 "Review your ingredients"
|   +-- pending count + unclear warning lines, each with "Looks right"   key: looks_right_{row_id}
|   +-- ingredient_table (ui/widgets/ingredient_table.py, C-06)   key: ingredient_table_{version}
|   +-- "Add an ingredient" box + "Add"     keys: add_ingredient_input, add_ingredient_button
|   +-- edit messages
|   +-- duplicate boxes: "Merge" / "Keep both"  keys: dup_merge_{group}, dup_keep_{group}
+-- Section 3 "Confirm"
|   +-- button "Confirm ingredient list"      key: confirm_list_button
|   +-- blocked reason caption
|   +-- after confirm: confirmed list + "Edit list"   key: edit_list_button
+-- (U3 adds preferences and results below; U4 the follow-up panel)
```

Streamlit has no `data-testid` attributes for custom elements; the fixed widget `key`s above are the stable automation handles (same approach as U1, U1-D15).

## 2. `ingredient_table.render(rows) -> list[TableRow]`

- Uses `st.data_editor` on a list of dicts with `num_rows="dynamic"` (add and delete rows) and a hidden `row_id` column.
- Columns: `Name` (TextColumn, editable, `max_chars=60`, required), `OK` (CheckboxColumn, editable), `Review` (text: "Needs review", "Duplicate - see below" or empty), `On receipt`, `Receipt text`, `Explanation`, `Source` (all read-only).
- Returns `TableRow` dicts (`row_id: str | None`, `name: str | None`, `ok: bool`) in table order; the domain function `apply_edits` turns them into rows (business-logic-model Section 4). The widget holds no rules.
- After any change the page stores the rows and redraws the table under a new key version, so the editor never re-applies old edits (U2-D16).
- Pantry staples hint under the table: "Add items you already have, such as oil, salt, rice or soy sauce, in the last row."

## 3. Messages (plain language, NFR-4.2)

| Situation | Text |
|---|---|
| More than 3 files | "You can upload at most three receipts. Only the first three are used." |
| `too_large` | "`<name>` is larger than 10 MB. Please choose a smaller image." |
| `unsupported_type` | "`<name>` is not a JPEG, PNG or WebP image." |
| `unreadable` (prepare) | "`<name>` could not be opened as an image." |
| `unreadable` (extract) | "Receipt N (`<name>`) couldn't be read. Please upload a clearer photo of it." |
| `not_a_receipt` | "Receipt N (`<name>`) doesn't look like a grocery receipt. Please upload a grocery receipt." |
| `invalid_output` / `unavailable` | `notices.model_error(kind)` text, prefixed "Receipt N:" |
| No food found on any receipt | "We didn't find any food on your receipts. You can add ingredients to the table yourself." |
| Pending | "N items need review." |
| Blocked: empty / too many | "Add at least one ingredient." / "Remove items until the list has 60 or fewer (now N)." |
| Re-extract warning | "Extracting again replaces your list and your edits. Click again to continue." |
| Confirmed | "Ingredient list confirmed (N items)." |

## 4. State and Interaction Notes

- All state is in `SessionStore` (images, names, extraction, rows, confirmed list); the page re-renders from it on every run.
- After a model call the page stores the result before showing any error, so a rerun never repeats a call (FR-10.2).
- When the uploader content changes after an extraction, Section 2 keeps the current list and Section 1 shows "Extract again (replaces list)".
- While a list is confirmed, the table is shown read-only (`st.dataframe`) until "Edit list".
- UI tests (`AppTest`, U1-D15) cover: upload limits, extract with `FakeLLMClient`, failed receipt message and replace, unclear highlight and resolve, duplicate merge, add / limit messages, confirm blocked and confirm.
