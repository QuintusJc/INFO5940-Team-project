# U5 Planner - Business Rules

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Unit**: U5 Planner | **Date**: 2026-12-15
**Stories**: US-PLN-01 to US-PLN-04; plus US-FUP-07 Scenario 2, US-FUP-09 Scenario 2, US-PLB-02 Scenario 2 (handoff), FR-6.6
**Questions**: Q1 to Q3 in `aidlc-docs/construction/plans/u5-planner-functional-design-plan.md`; rules that depend on them are marked **[Q1]** / **[Q2]** / **[Q3]** (written for the recommended options)

## 1. Planner Request (C-11 `propose`, FR-9.1 to FR-9.4)

| ID | Rule | Source |
|---|---|---|
| BR-N1 | The Planner asks for a description (1-500 characters, stripped) and the same four preferences as the Generator (U3 BR-F1 to BR-F3, own keys and defaults). The "Suggest dishes" button is disabled until the description has text | US-PLN-01 Scenario 1 |
| BR-N2 | `propose` builds `PlanRequest(source="planner", confirmed=None, description, preferences, dietary)` and runs the U3 pipeline (no clarifying question): same checks, Plan B, no-safe-plan and error handling as the Generator | FR-9.3, FR-9.4, US-PLN-01 Scenarios 2-3 |
| BR-N3 | A new Planner result replaces the Planner's current result (history kept for "Back"); `accepted` is reset, so the user sees "Use these dishes" again | US-PLN-01 Scenario 4 |
| BR-N4 | "Use these dishes" (shown under a plan) sets `accepted`; the shopping list section is shown while `accepted` is set and a plan exists | US-PLN-01 Scenario 4, FR-9.5 |

## 2. Handoff from the Generator (C-11 `from_generator`, FR-9.10, FR-6.6)

| ID | Rule | Source |
|---|---|---|
| BR-O1 | "Make a shopping list" is offered under every Generator result that has a plan (ok, Plan B, insufficient ingredients) and in U4's "What else do I need to buy?" list | US-PLN-04 Scenario 1, US-FUP-07 Scenario 2, US-PLB-02 Scenario 2 |
| BR-O2 | The handoff copies the current Generator result, its recipe preferences and the confirmed list into the Planner (`PlannerState`), with no model call; the Planner's history, marks, explanations, notice and conversation are reset; `accepted` is set so the shopping list shows at once | US-PLN-04 Scenarios 1-2, Journey C steps 3-4 |
| BR-O3 | The app then opens the Planner page (`st.switch_page`); where switching is not possible (tests), the Generator shows "Your shopping list is ready on the Planner page." | FR-9.10 |

## 3. Shopping List (C-20, FR-9.5 to FR-9.9, FR-9.11)

| ID | Rule | Source |
|---|---|---|
| BR-L1 | Built from the current Planner plan each time it is shown, never stored; every ingredient of every dish (any source) is on exactly one line | FR-9.9, US-PLN-02 Scenario 3, US-FUP-09 Scenario 2 |
| BR-L2 | Lines are combined by `shopping_key` (U2 `normalize_name`: "Green Onions" and "green onion" are one line); the name shown is the first spelling in the plan; lines keep plan order | FR-9.5 |
| BR-L3 | **[Q1]** Amounts with the same unit are summed (fractions kept exact, shown as decimals with at most 2 places, "5 cloves", "1.5 cups"); different units or amounts without a number are joined with " + " in first-seen order | US-PLN-02 Scenario 1 |
| BR-L4 | Store unit: the first non-empty `store_unit_hint` among the lines, shown as "about 1 bunch (approximate)". **Known limitation (accepted by the team 2026-12-15, Build and Test; no code change)**: the hint belongs to the first dish, not to the combined amount, so it can suggest too little when dishes share an ingredient (live run: "lime: 2 - about 1 lime (approximate)") | FR-9.6, A-6, US-PLN-02 Scenario 2 |
| BR-L5 | Auto-mark: when the Planner has a confirmed list (copied at the handoff or at a request from scratch, U5-D11), a line whose name `names_match`es a confirmed item is "already have" with the note "From your confirmed ingredient list", unless the user undid it (`planner_unmarked`) | FR-9.7, US-PLN-03 Scenarios 1-2, US-PLN-04 Scenario 2 |
| BR-L6 | Manual mark: any to-buy line can be marked "already have" and any already-have line unmarked; marks are kept by key, so they survive plan changes for the same ingredient; no confirmed list -> nothing auto-marked | FR-9.8, US-PLN-03 Scenarios 3-4 |
| BR-L7 | Display: two columns "To buy" and "Already have" (prototype grocery-ticket layout, D-15); each line "name: amount - about <store unit> (approximate)"; **[Q2]** each line starts with the U3 icon (bag icon when none matches); empty column says "Nothing here" | US-PLN-02, FR-9.11 |

## 4. Follow-Ups on the Planner Page (U4 reuse)

| ID | Rule | Source |
|---|---|---|
| BR-F1p | The U4 follow-up section is shown under the Planner plan with the Planner slot; plan changes go through the pipeline and the shopping list follows the new plan (BR-L1) | US-FUP-09 Scenario 2, Journey D step 3 |
| BR-F2p | **[Q3]** `FollowUpContext.confirmed` on the Planner = the handed-over confirmed list plus the names marked "already have" (unique by key, at most 60); `description` = the Planner description; `source="planner"` | FR-8.4 |
| BR-F3p | "What else do I need to buy?" on the Planner shows the U4 list without the "Make a shopping list" button (the list is already on the page) | US-FUP-07 |

## 5. Errors and Notices

| ID | Rule |
|---|---|
| BR-E1p | `unavailable` Planner results show `notices.model_error` with "Try again" (key `planner_retry`) re-running the same request (US-ERR-01) |
| BR-E2p | Every Planner plan shows the allergen and calorie notices (U3 BR-P5); the shopping list shows "Store units are approximate." |

## 6. Shared File Rule

`ui/pages/generator.py` gets the handoff button and moves its section 6 into the shared `ui/widgets/followup_section.py` (behaviour unchanged, U4 tests must still pass); `ui/widgets/preference_form.py` gets optional `key_prefix`, `submit_label` and `disabled` arguments (U3 defaults unchanged); `ui/session.py` additive methods; `app.py` registers the pages for navigation; `domain/shopping.py` (created by U4) gains the shopping-list functions.

## 7. Design Decisions Taken in U5 Functional Design

| ID | Decision | Reason |
|---|---|---|
| U5-D1 | `PlanSlot` gives the Generator and the Planner separate plan histories with one interface; the Generator keeps its existing session keys | The follow-up section and plan display are shared without mixing the two plans |
| U5-D2 | U4's follow-up section moves from `generator.py` to `ui/widgets/followup_section.py`, parameterized by slot, confirmed list, description and source | One implementation for both pages (U4: "panel reused by the Planner page") |
| U5-D3 | `ui/navigation.py` keeps the page objects registered by `app.py`; `go_to("planner")` switches page or returns False | `st.switch_page` needs the page object; pages are built in `app.py` |
| U5-D4 | The handoff sets `accepted`, so the shopping list shows at once | Journey C step 4 shows the list right after the handoff |
| U5-D5 | The shopping list includes every ingredient (any source); confirmed items are normally auto-marked | US-PLN-02 Scenario 3 ("no item that is not in a recipe") and US-PLN-04 Scenario 2 (to-buy = additional + unconfirmed pantry) |
| U5-D6 | **[Q1]** No unit conversion | Deterministic; no unit database (A-6) |
| U5-D7 | Marks are kept by `shopping_key` and survive plan changes | A follow-up that keeps "rice" should keep "rice" marked |
| U5-D8 | **[Q3]** Planner follow-ups treat marked items as "already have" ingredients | FR-8.4 wording |
| U5-D9 | `preference_form` gains `key_prefix`, `submit_label`, `disabled` | Same form on both pages without shared widget keys |
| U5-D10 | A Planner from scratch has no confirmed list, so the model must mark items as pantry or to buy (U3 BR-K5 flags any "confirmed" item) | U3 rule reused unchanged |
| U5-D11 | **(Code Generation)** `planner_confirmed` is a copy of the session's Generator confirmed list taken at the handoff **and** when a Planner request is made from scratch (if one exists). The request from scratch still sends `confirmed=None` (BR-N2); the copy is used only for auto-marks (BR-L5) and Planner follow-ups (BR-F2p) | FR-9.7 says auto-mark whenever a confirmed Generator list exists in the session, not only after a handoff; a copy keeps the Planner stable if the Generator list is edited later |
| U5-D12 | **(Code Generation)** `ui/navigation.py` keeps this browser session's page objects in `st.session_state` (not a module variable) | Page callbacks capture the session's `SessionStore`; a shared module variable would switch another user's page |
| U5-D13 | **(Code Generation, after the live run)** An amount that appears only once keeps its original text ("1 can (15 oz), drained"); the unit used for summing is the text before any "(" or "," ("1 cup (200 g)" + "1/2 cup" = "1.5 cups") | The live run showed model quantities with notes, which were shown mangled ("1 can oz drained"); BR-L3 is unchanged in meaning |

**Requirements and stories impact (standing rule)**: none. The rules implement FR-9 and US-PLN-01 to 04 as written; U5-D4 matches Journey C.
