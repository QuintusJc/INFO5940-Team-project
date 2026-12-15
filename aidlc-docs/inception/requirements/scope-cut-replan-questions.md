# ReceiptChef - Scope Cut and Construction Re-plan Questions

**Stage**: INCEPTION - Change Request (Revision 3), questions before revising artifacts
**Created**: 2026-12-14T22:44:34Z
**Request**: cut the ingredient-photo part of U2 (Dec 11 cut point passed; U2 handles receipts only; U1, U3, U4, U5 stay in scope); treat the prototype in `src/receiptchef/` (commit `07ef6ac` plus uncommitted asset and code changes) as reference only; re-plan Construction for the deadline of 2026-12-16 11:59 PM.

## What we found

- **Construction has not started.** All 6 Construction stages in `aidlc-state.md` are unchecked (first unchecked item: Functional Design, U1). There are no Construction plans, no `data/` folder, and no `tests/fixtures/` folder.
- **About 54 hours remain** (now 2026-12-14 5:44 PM ET; deadline 2026-12-16 11:59 PM ET). The old plan gave 8 days to Construction and 2 days to Build and Test.
- **Open gates**: no receipt fixtures in the repo (blocks U2 Code Generation); `data/dietary_terms.json` not written (blocks U3 dietary-check code; its format is defined in U3 Functional Design); technical-environment proposed changes C-14 to C-22 not reviewed.
- **Prototype**: `src/receiptchef/app.py` is at the same path as the approved app shell, so U1 Code Generation will replace it. Useful parts: `prepare_image` (matches FR-2.2), Pydantic schemas, the receipt review table, and the "Already have / To buy" grocery list with ingredient art (30 `.webp` icons plus `ingredient-catalog.json`). To be dropped: the dish-photo tab and `prompts/dish-pixel-art.md`. Also, the prototype runs a **sample mode with no API key**, which US-TRU-01 does not include.
- **Uncommitted work**: 13 new `.webp` icons, `ingredient-catalog.json`, `kitchen.py`, `app.py`, `tests/test_prototype.py` and `README.md` changes exist only in this working copy. The 13 `.png` files from commit `1c84544` are deleted locally.

Changes already decided by earlier approved answers (no question needed): US-UPL-04 and US-REV-04 and every "(Should)" photo scenario are marked **cut** (not deleted); Journey B uses its receipt fallback; photo-only requirements FR-2.11 to FR-2.17, FR-3.9, NFR-5.9, NFR-5.10 are marked cut; photo-only proposed changes in `technical-environment-proposed-changes.md` are withdrawn.

Please answer by filling in the letter after each `[Answer]:` tag. If no option fits, choose the last option (Other) and describe your choice.

---

## Question 1
How should the per-unit design stages run, given about 54 hours for 5 units?

A) Keep all three design stages (Functional Design, NFR Requirements, NFR Design) at minimal depth, each producing its own files, but present them together with **one approval gate per unit** (then a second gate for Code Generation). About 10 gates in total. (Recommended)

B) Keep the plan as approved: a separate approval gate for every stage of every unit (about 20 gates plus code-generation plan approvals)

C) Skip NFR Requirements and NFR Design as separate stages; record the NFR decisions (including the blocking PBT-09 Hypothesis decision) in each unit's Functional Design

D) Other (please describe after [Answer]: tag below)

[Answer]: A - one combined gate per unit keeps us inside 54 hours

## Question 2
How will the 5 units be built?

A) All units through this one session, in build order: U1, then U2 and U3, then U4 and U5. Owners review the artifacts for their unit before each gate. (Recommended: shared files such as `models.py` and `generator.py` stay consistent)

B) U1 in this session; after U1 is merged, each owner runs their own unit in their own session at the same time

C) Other (please describe after [Answer]: tag below)

[Answer]: A - one driver keeps shared files consistent

## Question 3
Who gives approval at each gate?

A) You approve every gate for the team

B) The unit owner approves their own unit's gates (U1 Shuyi, U2 Rita, U3 uki, U4 quintus, U5 zhigu); you approve the shared gates (this revision and Build and Test)

C) Other (please describe after [Answer]: tag below)

[Answer]: A - I approve every gate for the team

## Question 4
Which schedule should the re-plan use? (All times ET.)

A) Dec 14 evening: approve this revision, then U1 design and code. Dec 15 morning: U2 and U3. Dec 15 afternoon and evening: U4 and U5. Dec 16 until 6 PM: Build and Test, live receipt test, quality checklist, README. Dec 16 6 PM to 11:59 PM: buffer and submission. (Recommended)

B) Same order, but U2 to U5 all on Dec 15 with a check-in at Dec 15 9 PM, and Build and Test on all of Dec 16 with no separate buffer

C) Other (please describe after [Answer]: tag below)

[Answer]: A - leaves Dec 16 evening as a buffer

## Question 5
If the schedule slips, what is cut next? (U1, U3, U4 and U5 stay in scope as you decided; this only sets a fallback.)

A) No further feature cuts. Reduce test depth instead: keep the blocking PBT rules, keep tests for dietary safety and calorie totals, and lower the 80% coverage target if needed

B) Agree a fallback list now: first the free-text chat (US-FUP-08), then "Suggest other meals" (US-FUP-06). Buttons and the Planner stay

C) Decide at a checkpoint on Dec 15 at 9 PM, using what is working by then

D) Other (please describe after [Answer]: tag below)

[Answer]: A - keep all features; reduce test depth but keep dietary-safety and calorie-total tests

## Question 6
With photos cut, how much of the photo design should stay in the shared models and U2?

A) Remove the photo design: `ExtractedItem` keeps only receipt fields (no `seen_as`, `label_text`, `alternatives`, `is_unknown_container`), no `wrong_area` / `no_food` statuses, no `resolve_unclear`, no Source column showing photos. Design decisions D-7 to D-10 are marked cut. U2 is renamed back to **Receipt Intake**. (Recommended: less code and fewer tests)

B) Same as A, but keep the name **Ingredient Intake**

C) Keep the photo-ready models and statuses (unused fields) so photos can be added later; build only the receipt UI and prompt

D) Other (please describe after [Answer]: tag below)

[Answer]: A - less code and fewer tests

## Question 7
The cut rule (CR-CQ4: A) says the team updates `vision.md` and `README.md` and tells the TA. Who does the document part?

A) I update `vision.md` (mark ingredient-photo recognition as cut) and rewrite the `README.md` sections that describe the prototype's dish-photo mode, as part of this revision. The team tells the TA. (Recommended)

B) The team updates `vision.md` and `README.md` and tells the TA; I change only `aidlc-docs/`

C) Other (please describe after [Answer]: tag below)

[Answer]: A - the team will tell the TA

## Question 8
What should happen to the uncommitted prototype changes (13 new icons, catalog, code, tests, README)?

A) Commit them as they are on a new branch now, as a reference snapshot, before any Construction code replaces them. (Recommended: the new icons exist only in this working copy)

B) Leave them uncommitted; Code Generation copies the icons it needs into the new layout

C) Other (please describe after [Answer]: tag below)

[Answer]: A - the new icons exist only in this working copy

## Question 9
What happens to the prototype files once Code Generation has adapted their useful parts?

A) Delete `kitchen.py`, `prompts/dish-pixel-art.md`, `tests/test_prototype.py` and the dish-photo parts of `app.py` when their replacements are generated. Git history keeps them. (Recommended)

B) Move the whole prototype into a `prototype/` folder now and leave it untouched

C) Keep them in place until Build and Test, then delete

D) Other (please describe after [Answer]: tag below)

[Answer]: A - git history keeps them

## Question 10
Where should the ingredient art be used? This is a new UI feature, so it will be added to the requirements. Bundled static images do not break NFR-1.6, which bans image-generation APIs, but the README should credit where the art came from.

A) Shopping-list view only ("Already have" and "To buy", U5), with the generic bag icon for unmatched items. Added as a **Could** requirement

B) Shopping-list view and the dish ingredient lists on the results cards (U3 and U5)

C) Shopping-list view and the ingredient review table (U2 and U5)

D) Do not use the art

E) Other (please describe after [Answer]: tag below; please also say who made the art and under which license, for the README credit)

[Answer]: B - shopping list and the dish ingredient lists on the results cards

## Question 11
The prototype has a **sample mode** that works with no API key, using saved data. US-TRU-01 currently shows only a setup message when the key is missing. Should the new app have a sample mode?

A) No. Follow US-TRU-01 as written (setup message only). (Recommended for scope)

B) Yes, as a **Could** requirement: a "Try a sample receipt" button that runs Journey A with recorded responses from `FakeLLMClient`, useful if API credits fail during the demo

C) Other (please describe after [Answer]: tag below)

[Answer]: B - a Could requirement, as a backup for the demo if API credits fail

## Question 12
What is the status of the receipt fixtures (each member was to collect 1-2 receipts with expected-ingredients JSON, before U2 Code Generation)?

A) Collected. They will be in `tests/fixtures/receipts/` by Dec 15 9 AM

B) Not collected. Use a smaller set: the Wegmans receipt from the prototype sample plus at least 2 more, by Dec 15 noon

C) Other (please describe after [Answer]: tag below)

[Answer]: B - not collected; use the Wegmans sample plus at least 2 more by Dec 15 noon

## Question 13
`data/dietary_terms.json` must be written by the team after U3 Functional Design defines its format, and reviewed before the dietary-check code (Follow-Up 2 A, no placeholder file). How should this work now?

A) Keep the gate. The team writes and reviews the file within about 2 hours of U3 Functional Design approval on Dec 15. Other U3 code is generated while waiting

B) Change the rule: I draft the file from the format, and the team reviews and corrects it before the dietary-check code is generated

C) Other (please describe after [Answer]: tag below)

[Answer]: B - draft it from the format; the team reviews and corrects it before the dietary-check code is generated
