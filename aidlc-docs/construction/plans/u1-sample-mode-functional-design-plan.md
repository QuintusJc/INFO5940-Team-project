# U1 Could Slot (Sample Mode) - Functional Design Plan

**Stage**: CONSTRUCTION - Functional Design (minimal, R3-Q1 A) | **Unit**: U1 Could slot - sample mode | **Date**: 2026-12-15
**Inputs**: `unit-of-work.md` (U1 Could slot), `application-design.md` (C-01, C-28, D-14, `SampleResponses`), `requirements.md` (FR-10.5, NFR-3.2, NFR-5.11, A-10, A-11), `stories.md` (US-TRU-04 Scenarios 1-6), prototype snapshot `e797206` (`SAMPLE_RECEIPT`, `RECEIPT_RECIPE`, `SAMPLE_RECIPE`), U1 to U5 code (`ErrorKind` "sample_mode" and its notice already exist)

## Steps

- [x] Analyze US-TRU-04, FR-10.5, D-14 and the prototype sample data
- [x] Define `SampleResponses`, `SampleLLMClient`, the recorded data file and the session flag -> `domain-entities.md`
- [x] Define rules for turning sample mode on and off, the sample receipt, the recorded plan, dietary checks, disabled actions -> `business-rules.md`
- [x] Define the flows -> `business-logic-model.md`
- [x] Define the setup-message offer, Settings toggle, banner, Generator sample receipt, disabled controls -> `frontend-components.md`
- [x] Identify testable properties (PBT-01) -> `domain-entities.md` Section 5 (TP-S-1 to TP-S-3)
- [x] Record decisions S-D1 to S-D8 -> `business-rules.md` Section 6
- [x] Check impact on requirements and stories (standing rule): none (see `business-rules.md` end)

## Questions

Please fill in the letter after `[Answer]:`. If left blank at the Gate 1 approval, the recommended option stands.

### Question 1 - Recipe preferences in sample mode
The recorded plan has 2 Chinese dishes in about 30 minutes. The real checks run on it.

A) Keep the preference form usable; if the user picks something else (for example 3 dishes or 15 minutes), the normal checks run and the recorded plan is shown as Plan B with its differences listed (real behavior, no extra code) (recommended)
B) Lock the form to the sample's preferences in sample mode, so the demo always shows the plan without differences
X) Other (please describe after [Answer]: tag below)

[Answer]: A (left blank at Gate 1 approval; recommended option stands)
