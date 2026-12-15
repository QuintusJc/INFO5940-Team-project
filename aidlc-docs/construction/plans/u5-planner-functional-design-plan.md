# U5 Planner - Functional Design Plan

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U5 Planner | **Date**: 2026-12-15
**Inputs**: `unit-of-work.md` (U5), `unit-of-work-story-map.md`, `services.md` S-4, `component-methods.md` (C-04, C-06, C-07, C-11, C-20, U3 / U4 rows), `requirements.md` (FR-6.6, FR-9.1 to FR-9.11, FR-8.4, A-6), `stories.md` (US-PLN-01 to 04, US-FUP-07 Scenario 2, US-FUP-09 Scenario 2, US-PLB-02 Scenario 2, Journeys C and D), U1 to U4 code

## Steps

- [x] Analyze the U5 unit definition, its 4 stories, the handoff scenarios left by U3 / U4 and S-4
- [x] Define the planner slot, handoff state, shopping list rules and quantity combining -> `domain-entities.md`
- [x] Define rules for Planner requests, handoff, shopping list, marks, follow-ups on the Planner page -> `business-rules.md`
- [x] Define the flows -> `business-logic-model.md`
- [x] Define the Planner page, shopping list view, handoff buttons and the shared follow-up section -> `frontend-components.md`
- [x] Identify testable properties (PBT-01) -> `domain-entities.md` Section 6 (TP-U5-1 to TP-U5-6)
- [x] Record decisions U5-D1 to U5-D10 -> `business-rules.md` Section 7
- [x] Check impact on requirements and stories (standing rule): none (see `business-rules.md` end)

## Questions

Please fill in the letter after `[Answer]:`. If left blank at the Gate 1 approval, the recommended option stands.

### Question 1 - Combining amounts that use different units
FR-9.5 combines repeated ingredients "into a total amount in recipe units". Dish 1 may say "2 tbsp" of soy sauce and dish 2 "1/4 cup".

A) Add up amounts with the same unit ("2 cloves" + "3 cloves" = "5 cloves"); keep different units side by side ("2 tbsp + 1/4 cup"); no conversion (recommended: exact and predictable)
B) Also convert common kitchen units to one unit (tsp / tbsp / cup, g / kg, oz / lb) before adding
X) Other (please describe after [Answer]: tag below)

[Answer]: A (left blank at Gate 1 approval; recommended option stands)

### Question 2 - Ingredient icons on the shopping list (Could, FR-9.11)
The U3 icon widget already exists.

A) Show the icon (or the bag icon) next to every "To buy" and "Already have" line (small: reuses U3's widget) (recommended)
B) Skip the icons on the shopping list
X) Other (please describe after [Answer]: tag below)

[Answer]: A (left blank at Gate 1 approval; recommended option stands)

### Question 3 - Planner's "already have" list for follow-ups (FR-8.4)
Follow-ups on the Planner page use "Planner's already have list" instead of the Generator's confirmed list.

A) The confirmed list carried over from the Generator (if any) plus the items the user marked "already have" (recommended)
B) Only the confirmed list carried over from the Generator
X) Other (please describe after [Answer]: tag below)

[Answer]: A (left blank at Gate 1 approval; recommended option stands)
