# U3 Recipe Engine - Functional Design Plan

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U3 Recipe Engine | **Date**: 2026-12-15
**Inputs**: `unit-of-work.md` (U3), `unit-of-work-story-map.md`, `component-methods.md` (C-06, C-09, C-12, C-16 to C-19, C-25, C-27, Sections 8-9), `application-design.md` S-2 and Journey B, `requirements.md` (FR-1.7 to FR-1.9, FR-4 to FR-7, NFR-2.4, NFR-3.2, NFR-4, NFR-6.3, Q8, D-1, D-4), `stories.md` (US-GEN, US-RES, US-PLB, US-TRU-03, Journeys A-C), U1 and U2 code

## Steps

- [x] Analyze the U3 unit definition, its 8 stories, the S-2 pipeline and D-1 / D-4
- [x] Define the request, model schema, bundled data formats (`dietary_terms.json`, `reference_recipes.json`, icon catalog) -> `domain-entities.md`
- [x] Define rules for preferences, pipeline, calories, checks, dietary conflicts, Plan B / insufficient / no safe plan, prompts and display -> `business-rules.md`
- [x] Define the flows (generate, pipeline loop, checks, conflicts, display, regenerate offer, prototype clean-up) -> `business-logic-model.md`
- [x] Define the Generator sections, preference form, plan view and icon widget -> `frontend-components.md`
- [x] Identify testable properties (PBT-01) -> `domain-entities.md` Section 6 (TP-U3-1 to TP-U3-9)
- [x] Record decisions U3-D1 to U3-D16 -> `business-rules.md` Section 8; method-level changes -> `component-methods.md` Section 10
- [x] Check impact on requirements and stories (standing rule): none

## Questions

Please fill in the letter after `[Answer]:`. If left blank at the Gate 1 approval, the recommended option stands.

### Question 1 - How strict is the Halal check?
The term list can reliably catch pork, lard, gelatin and alcohol. Whether chicken or beef is halal depends on how it was slaughtered, which a recipe cannot show.

A) Block pork, lard, non-halal gelatin and alcohol (wine, beer, rum, mirin, sake); allow other meat; ask the model to write "halal chicken" etc.; show "Use halal-certified meat." on plans when Halal is selected (recommended)
B) As A, and also treat any meat ingredient not named "halal ..." as a dietary problem (stricter, but more revisions and more Plan B / no-safe-plan results for Halal users)
X) Other (please describe after [Answer]: tag below)

[Answer]: A (left blank at Gate 1 approval, 2026-12-15; recommended option stands)

### Question 2 - Ingredient icons (Could, FR-6.7)
The icons, catalog and bag icon are already in `assets/`. The schedule places the icons in U3 (`unit-of-work.md` Section 7); A-11 says Could items are built only if their slot is reached.

A) Build the icons as the last U3 steps before Gate 2 (small: one pure function, one widget, one loader; U5 reuses them) (recommended)
B) Skip icons in U3; revisit after U5 if time is left
X) Other (please describe after [Answer]: tag below)

[Answer]: A (left blank at Gate 1 approval, 2026-12-15; recommended option stands)
