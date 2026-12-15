# U2 Receipt Intake - Functional Design Plan

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U2 Receipt Intake | **Date**: 2026-12-15
**Inputs**: `unit-of-work.md` (U2), `unit-of-work-story-map.md`, `component-methods.md` (C-03, C-06, C-08, C-12, C-15, C-23, Section 8), `requirements.md` (FR-2, FR-3, NFR-2, NFR-3.2, NFR-5.4 to NFR-5.6, A-2 to A-4, A-7), `stories.md` (US-UPL-01 to 03, US-REV-01 to 03, US-TRU-02, Journeys A and B), U1 code and design, the two receipt fixtures

## Steps

- [x] Analyze the U2 unit definition and its 7 stories; confirm the photo part stays cut (D-12)
- [x] Define the extraction schema, U2 domain types, session additions and the receipt fixture format -> `domain-entities.md` (Sections 2 to 5)
- [x] Define business rules for intake, extraction, privacy guard, merging and duplicates, review, confirmation -> `business-rules.md`
- [x] Define the flows (upload, extract, replace / retry, review, confirm, live test) -> `business-logic-model.md`
- [x] Define the Generator page sections, the ingredient table and messages -> `frontend-components.md`
- [x] Identify testable properties (PBT-01) -> `domain-entities.md` Section 7 (TP-U2-1 to TP-U2-10)
- [x] Record decisions U2-D1 to U2-D14 and the shared-contract note (Q4 A rule) -> `business-rules.md` Section 7, `domain-entities.md` Section 6; method-level changes -> `component-methods.md` Section 9
- [x] Draft the expected-ingredients files for the two fixtures in the new format -> `tests/fixtures/receipts/wegmans-produce-long.expected.json` (29 food lines), `wegmans-candy-short.expected.json` (9 food lines)
- [x] Check impact on requirements and stories (standing rule): none from the rules; Q2 below may change NFR-5.5 wording

## Questions

Please fill in the letter after `[Answer]:`. If left blank at the Gate 1 approval, the recommended option stands.

### Question 1 - Which bought items count as food?
FR-2.5 lists bags, detergent, tax and totals as non-food, but your receipts also have candy, gum, coffee, donuts, medicine and a book. The status the model gives decides what appears in the review table (non-food is never shown), and the expected-ingredients drafts depend on it.

A) Anything meant to be eaten or drunk is `food` (candy, snacks, drinks, coffee, bakery); chewing gum, medicine, supplements and other non-edible items are `non_food`. The user deletes what they will not cook with (recommended; the drafts use this)
B) Only things a recipe could use are `food`; ready-to-eat candy, snacks, drinks and bakery items are `non_food` (shorter list, but the model has to judge "cooking use", and items like chocolate chips or nuts become borderline)
C) As A, but ready-to-eat items are `unclear`, so the user must decide each one before confirming (more review clicks; the candy receipt would be almost all "needs review")
X) Other (please describe after [Answer]: tag below)

[Answer]: A (Shuyi, 2026-12-15)

### Question 2 - The third receipt fixture and NFR-5.5
NFR-5.5 (and R3-Q12) say the fixtures are "the Wegmans receipt used by the prototype sample plus at least 2 more". The two new fixtures are both Wegmans; you plan to add either the prototype's Wegmans receipt image or one more receipt as the third.

A) The third is the prototype's Wegmans sample receipt image: NFR-5.5 is unchanged; I draft its expected file from the prototype's 13 lines when the image arrives (recommended if the image can be found)
B) The third is another receipt: NFR-5.5 is reworded to "at least 3 real receipts (other stores preferred)", dropping the prototype receipt; the sample mode data (Could slot) is not affected because it bundles no image
X) Other (please describe after [Answer]: tag below)

[Answer]: A (Shuyi, 2026-12-15)
