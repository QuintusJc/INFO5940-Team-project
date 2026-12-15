# U1 Foundation - Functional Design Plan

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U1 Foundation | **Date**: 2026-12-14
**Inputs**: `unit-of-work.md` (U1), `component-methods.md`, `components.md`, `requirements.md` (FR-1, FR-10, NFR-1, NFR-2), `stories.md` (US-ONB-01 to 03, US-TRU-01, US-ERR-01)

## Steps

- [x] Analyze the U1 unit definition and its 5 Must stories (US-TRU-04 belongs to the later Could slot)
- [x] Define domain entities and field rules; add the types Application Design named without defining (`PromptParts`, `PromptMessage`, `PreparedImage`) -> `domain-entities.md`
- [x] Define business rules for preferences, startup routing, configuration, model calls, errors and logging -> `business-rules.md`
- [x] Define the business logic flows (start-up, onboarding, settings, model call, error/progress pattern, logging) -> `business-logic-model.md`
- [x] Define the frontend components (pages, setup message, notices, error texts) -> `frontend-components.md`
- [x] Identify testable properties (PBT-01) -> `domain-entities.md` Section 4
- [x] Record design decisions U1-D1 to U1-D17 (`business-rules.md` Section 6) and reflect method-level changes in `component-methods.md`
- [x] Check impact on requirements and stories (standing rule): none

## Questions

No open questions for Functional Design. The decisions use the approved requirements and Application Design; each is listed in `business-rules.md` Section 6 so the team can override any of them at the Gate 1 review.
