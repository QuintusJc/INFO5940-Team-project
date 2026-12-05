# ReceiptChef - Ingredient-Photo Recognition Change Questions

**Stage**: INCEPTION - Change Request (revising approved Requirements, User Stories, Application Design, and Units Generation)
**Trigger**: TA milestone feedback; team updated `vision.md` and `README.md` in commit `51ca0e2` ("Add ingredient-photo recognition per TA feedback")
**Created**: 2026-12-05

Please answer each question by filling in the letter after the `[Answer]:` tag. If no option fits, choose the last option (Other) and describe your choice after the tag. Where an option is marked **(Recommended)**, that is the AI's suggestion only; the team decides.
---

## 0. What the Updated vision.md and README.md Already Decide

These points are taken as settled and are **not** asked again:

- Generator accepts receipts, ingredient photos, or both: up to 3 receipt images **and** up to 3 ingredient photos per request.
- Photos can show a fridge shelf, a pantry shelf, or groceries on a counter. The model names visible food, including unlabeled produce and packaged foods with non-English labels.
- Photo recognition names ingredients only. It does **not** estimate the amount left.
- Items the model is unsure about are marked for the user to confirm, with the model's best guess.
- All items go into the same editable ingredient list, which shows whether each item came from a receipt or a photo.
- If an image cannot be read or shows no food, the app asks for a clearer upload.
- Out of scope: recognizing cooked dishes, generating images, estimating quantities from photos.
- Same model (`claude-sonnet-5-5`), same app-coordinated flow, no separate image-recognition model.

## 0.1 Impact Summary (for context)

| Approved artifact | What changes |
|---|---|
| `requirements.md` | FR-2 and FR-3 broadened from receipts to receipts + photos; NFR-2 privacy, NFR-3 cost, NFR-5 testing; Section 5 out of scope; new key decisions; traceability to the new vision open questions |
| `stories.md` | Epic UPL and REV stories; Journey A or a new journey; QC checklist; coverage table; possibly personas |
| Application design | Upload section of Generator page; extraction service and prompts; models (`ReceiptItem`, `IngredientRow.source`, `ImageExtraction.status`); image prep; tests and fixtures |
| Units of work | U2 scope, stories, fixtures gate, schedule |

No Construction work exists yet, so nothing has to be rebuilt; only documents change.

---

## Part A - Requirements

## Question 1
How should the user upload receipts and ingredient photos on the Generator page?

A) Two separate upload areas: "Receipts (up to 3)" and "Ingredient photos (up to 3)". Each area uses its own prompt. (Recommended: simplest to build and test, and the 3 + 3 limits are obvious to the user)

B) One upload area for up to 6 images; the user marks each image as "Receipt" or "Photo" before extraction

C) One upload area for up to 6 images; the model decides whether each image is a receipt or an ingredient photo

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 2
If an image is uploaded in the wrong area (for example, a receipt in the photo area), what should happen?

A) Treat it as unreadable for that area: show which image failed and ask the user to move it to the correct area. No items are added from it. (Recommended: one prompt per area, predictable behavior)

B) Extract it anyway using the right prompt, and show a note that it was handled as the other type

C) Not applicable (we chose Question 1 option B or C)

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 3
For a photo item, what should the review table show in place of the receipt's "raw text" column?

A) A short description of what the model saw and where (for example, "green leafy vegetable, middle shelf"), plus any readable label text in its original language (for example, "老干妈") (Recommended: helps the user find the item in their own photo)

B) Only a short description of what the model saw; no label text

C) Only the best-guess name; leave the raw-text column empty for photo items

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 4
When the model is unsure about a photo item (for example, bok choy vs. choy sum), what should it return?

A) One best guess plus up to 3 alternative names that the user can pick from, and a short explanation (Recommended: fast to resolve for produce that looks alike)

B) One best guess and a short explanation only (same as unclear receipt items)

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 5
How should the model handle opaque or unlabeled containers (leftover boxes, jars with no visible label, wrapped packages)?

A) List each one as an unclear item named "Unknown container" with a short location description, so the user can name it or remove it (Recommended: never silently guesses, but the user can still use the food)

B) Skip them entirely; the user can add them manually

C) Let the model guess the contents and mark them unclear like any other unsure item

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 6
Should there be a limit on how many items per photo are marked for confirmation? (vision.md open question: "how many confirmations per photo are acceptable before the step feels slow?")

A) No limit: every unsure item is marked. During testing we record the number of confirmations per photo and revisit after the MVP (Recommended: the ingredient list feeds the dietary check, so we should not hide unsure items)

B) Limit to 5 unsure items per photo; any further unsure items are left out of the list and the user is told how many were left out

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 7
When the same ingredient appears on a receipt and in a photo (for example, eggs on the receipt and eggs in the fridge photo), what should happen?

A) Flag them as duplicates for review, the same as repeated receipt items (assumption A-2); the review row shows both sources (Recommended: consistent with the approved rule)

B) Merge them automatically when the names match exactly, and show both source labels on the single row

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 8
Photos of a fridge or counter may also show people, mail, ID cards, medication labels, or screens. How should the app protect this information? (FR-2.9 already covers payment details on receipts)

A) Prompt rule: the model ignores people and non-food personal items and never returns their text, **plus** a short reminder next to the photo upload area to frame only food (Recommended)

B) Prompt rule only, no UI reminder

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 9
How should ingredient photos be handled after extraction? (vision.md open question, updated)

A) Same as receipt images (Q11): kept in memory for the current session only so extraction can be re-run, EXIF and GPS removed before sending, never written to disk (Recommended)

B) Discard each photo from memory as soon as its extraction succeeds

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 10
Which photo test fixtures should we collect? (vision.md open question: "which kinds of ingredient photos should we prioritize for testing?")

A) 6-10 photos from team members' own kitchens: at least 2 fridge shelves, 2 pantry shelves, 2 counter layouts, at least one with non-English packaging and one with look-alike produce; each paired with an expected-ingredients JSON. No people or personal documents in frame (Recommended)

B) 3-5 photos, mainly fridge shelves (the most common case)

C) Other (please describe after [Answer]: tag below)

[Answer]: C

## Question 11
How should the manually run live photo test report results? README says we check "for missed and wrongly named items".

A) Report two numbers per photo and overall: percentage of expected ingredients found, and count of wrongly named items (named items not in the expected list). Also report confirmations per photo. No pass/fail threshold, same as receipts (Q21) (Recommended)

B) Same report as A, but fail the test if fewer than 70% of expected ingredients are found

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 12
`technical-environment.md` still describes receipts only (for example, "Input: one to three receipt photos"). How should it be updated?

A) Add proposed changes (C-14 onward) to `technical-environment-proposed-changes.md` for team review, the same way as before (Q6: C); do not edit `technical-environment.md` directly (Recommended: Zhiqu owns that document)

B) Edit `technical-environment.md` directly as part of this change

C) Leave it unchanged for now

D) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Part B - User Stories

## Question 13
The approved story budget is 25-35 stories (CQ2: B), and there are 33 now. How should photo recognition be added?

A) Raise the budget to 25-37 and add new stories: upload ingredient photos (UPL), recognize items in photos (UPL), and resolve unsure photo items (REV). Existing stories are updated to mention both sources where needed (about 36 stories) (Recommended: photo-specific acceptance criteria stay testable on their own)

B) Stay within 35: add 2 new stories (upload and recognize photos; resolve unsure photo items) and broaden existing stories for the rest

C) Add no new stories: broaden existing UPL and REV stories to cover both receipts and photos

D) Other (please describe after [Answer]: tag below)

[Answer]: B

## Question 14
Which persona should carry the ingredient-photo stories?

A) Extend an existing persona: P2 Omar also buys halal meat and produce at a local market that gives no itemized receipt, so he photographs his fridge (Recommended: ties photos to the no-receipt use case in README and to his allergy, which tests the dietary check on photo items)

B) Extend P1 Mei: she photographs groceries from home packed with non-English labels

C) Add a new persona P4 focused on photos

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 15
How should the demo journeys change?

A) Add a new Journey E: photo-only Generator flow (fridge photo, resolve unsure items, generate). Keep Journeys A-D unchanged (Recommended: the receipt happy path stays stable for the demo)

B) Change Journey A to use one receipt plus one fridge photo; no new journey

C) Both: add Journey E and also add one photo to Journey A

D) Other (please describe after [Answer]: tag below)

[Answer]: B

---

## Part C - Application Design

## Question 16
How should the extraction service and models change?

A) Rename `ReceiptExtractionService` to `IngredientExtractionService` with one method that takes receipts and photos and runs one vision call per image in order (receipts first). Add a separate `photo_extraction_prompt`. Generalize `ReceiptItem` into `ExtractedItem` with a `source_kind` field ("receipt" or "photo"). Keep the merge and duplicate logic in `domain/ingredients.py` shared (Recommended)

B) Keep `ReceiptExtractionService` unchanged and add a separate `PhotoExtractionService` with its own models; the Generator page merges both results

C) Other (please describe after [Answer]: tag below)

[Answer]: A

---

## Part D - Units of Work

## Question 17
Which unit should own ingredient-photo recognition?

A) U2, renamed from "Receipt Intake" to "Ingredient Intake": it already owns image prep, extraction, merge, and the review table (Recommended: no new hand-offs)

B) A new unit U6 "Photo Intake", built after U2

C) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 18
The approved schedule had U1 running 2026-11-27 to 12-01 and U2 / U3 from 12-01, but Construction has not started yet (today is 2026-12-05; deadline 2026-12-16). How should the units schedule be updated?

A) Re-plan from today with compressed windows (for example, U1 12-06 to 12-07; U2 and U3 in parallel 12-08 to 12-11; U4 and U5 in parallel 12-11 to 12-13; Build and Test 12-14 to 12-15) and mark the photo parts of U2 as the first thing to cut if time runs short

B) Re-plan from today with the same compressed windows, but treat photo recognition as Must-have (not cut first)

C) Keep the dates as written and only add the photo work to U2

D) Other (please describe after [Answer]: tag below)

[Answer]: A

## Question 19
Unit owners were to be agreed at the Thursday 2026-11-26 meeting. Should they be recorded now?

A) Yes: owners are listed after the [Answer]: tag below (unit: names)

B) Not yet: keep owners blank; we will record them before Construction starts

C) Other (please describe after [Answer]: tag below)

[Answer]: A
