# ReceiptChef - Execution Plan

**Stage**: INCEPTION - Workflow Planning
**Date**: 2026-11-24
**Inputs**: `requirements.md` (approved), `stories.md` and `personas.md` (approved), `aidlc-state.md`
**Revision 2 (2026-12-05)**: re-checked after the ingredient-photo recognition change (requirements Revision 2 and stories Revision 2, both approved). Stage list unchanged; timeline, quality gates, and risk updated. See Section "Revision 2 Re-check" at the end. Changed text marked **[R2]**.
**Revision 3 (2026-12-14)**: re-checked after the photo cut and Construction re-plan (R3-Q1 to R3-Q5). Stage list unchanged; gating, timeline, quality gates, and risk updated. See Section "Revision 3 Re-check" at the end. Changed text marked **[R3]**.

---

## Detailed Analysis Summary

### Transformation Scope
Not applicable (greenfield project; no existing code).

### Change Impact Assessment
- **User-facing changes**: Yes. The whole product is new: onboarding, Generator (upload, review, preferences, results, Plan B), follow-up buttons and chat, Planner with shopping list (33 stories).
- **Structural changes**: Yes. New application with several components: Streamlit UI, a single LLM client, receipt extraction, the app-coordinated recipe pipeline (reference lookup, generate, calculate, check, revise), Plan B logic, follow-up handling, shopping-list logic, and a preferences store.
- **Data model changes**: Yes. New Pydantic models (for example `ReceiptItem`, `ConfirmedIngredient`, `DietaryPreferences`, `RecipePreferences`, `Recipe`, `MealPlan`, `ShoppingListItem`, `FollowUpRequest`), a local preferences JSON file, and the bundled `data/reference_recipes.json`.
- **API changes**: No public API. Internal interfaces only, plus the outbound Anthropic API (vision and structured JSON output).
- **NFR impact**: Yes. Privacy (EXIF stripping, no disk writes, redacted logging), prompt-injection limits, cost limits (3 generation calls, 4,000 output tokens, one retry), testability (fake LLM client, 80% coverage), and property-based testing (Partial; Hypothesis).

### Risk Assessment
- **Risk Level**: Medium. Greenfield and local only, but relies on non-deterministic model output and dietary safety rules, with a fixed December 16 deadline and five people working in parallel.
- **Rollback Complexity**: Easy (local app, Git history, no deployed infrastructure).
- **Testing Complexity**: Moderate. Pure functions are easy to test; model-dependent behavior needs recorded responses, fixture receipts, and the manual quality checklist (QC-1 to QC-13).

---

## Workflow Visualization

```mermaid
flowchart TD
    Start(["User Request"])

    subgraph INCEPTION["INCEPTION PHASE"]
        WD["Workspace Detection<br/><b>COMPLETED</b>"]
        RE["Reverse Engineering<br/><b>SKIP</b>"]
        RA["Requirements Analysis<br/><b>COMPLETED</b>"]
        US["User Stories<br/><b>COMPLETED</b>"]
        WP["Workflow Planning<br/><b>IN PROGRESS</b>"]
        AD["Application Design<br/><b>EXECUTE</b>"]
        UG["Units Generation<br/>Planning + Generation<br/><b>EXECUTE</b>"]
    end

    MS{{"Milestone stop<br/>after Units Generation"}}

    subgraph CONSTRUCTION["CONSTRUCTION PHASE - later session"]
        FD["Functional Design<br/><b>EXECUTE</b>"]
        NFRA["NFR Requirements<br/><b>EXECUTE</b>"]
        NFRD["NFR Design<br/><b>EXECUTE</b>"]
        ID["Infrastructure Design<br/><b>SKIP</b>"]
        CG["Code Generation<br/>Planning + Generation<br/><b>EXECUTE</b>"]
        BT["Build and Test<br/><b>EXECUTE</b>"]
    end

    subgraph OPERATIONS["OPERATIONS PHASE"]
        OPS["Operations<br/><b>PLACEHOLDER</b>"]
    end

    Start --> WD
    WD --> RA
    RA --> US
    US --> WP
    WP --> AD
    AD --> UG
    UG --> MS
    MS --> FD
    FD --> NFRA
    NFRA --> NFRD
    NFRD --> CG
    CG --> BT
    BT --> End(["Complete"])

    style WD fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style RA fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style US fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style WP fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style RE fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style AD fill:#FFA726,stroke:#E65100,stroke-width:3px,stroke-dasharray: 5 5,color:#000
    style UG fill:#FFA726,stroke:#E65100,stroke-width:3px,stroke-dasharray: 5 5,color:#000
    style FD fill:#FFA726,stroke:#E65100,stroke-width:3px,stroke-dasharray: 5 5,color:#000
    style NFRA fill:#FFA726,stroke:#E65100,stroke-width:3px,stroke-dasharray: 5 5,color:#000
    style NFRD fill:#FFA726,stroke:#E65100,stroke-width:3px,stroke-dasharray: 5 5,color:#000
    style ID fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style CG fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style BT fill:#4CAF50,stroke:#1B5E20,stroke-width:3px,color:#fff
    style OPS fill:#BDBDBD,stroke:#424242,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style MS fill:#FFF59D,stroke:#F57F17,stroke-width:2px,color:#000
    style Start fill:#CE93D8,stroke:#6A1B9A,stroke-width:3px,color:#000
    style End fill:#CE93D8,stroke:#6A1B9A,stroke-width:3px,color:#000
    style INCEPTION fill:#BBDEFB
    style CONSTRUCTION fill:#C8E6C9
    style OPERATIONS fill:#FFF59D

    linkStyle default stroke:#333,stroke-width:2px
```

**Text alternative**: Workspace Detection (completed) -> Reverse Engineering (skipped, greenfield) -> Requirements Analysis (completed) -> User Stories (completed) -> Workflow Planning (in progress) -> Application Design (execute) -> Units Generation (execute) -> **milestone stop** -> in a later session: Functional Design, NFR Requirements, NFR Design (execute per unit), Infrastructure Design (skip), Code Generation and Build and Test (always) -> Operations (placeholder).

---

## Phases to Execute

### 🔵 INCEPTION PHASE
- [x] Workspace Detection (COMPLETED)
- [x] Reverse Engineering (SKIPPED - greenfield, no existing code)
- [x] Requirements Analysis (COMPLETED)
- [x] User Stories (COMPLETED - 3 personas, 33 stories)
- [x] Workflow Planning (IN PROGRESS)
- [ ] Application Design - **EXECUTE**
  - **Rationale**: Several new components need defined responsibilities, methods, and dependencies: UI pages, `llm_client`, receipt extraction, image preparation, the recipe pipeline (reference lookup, calculate, check, revise), Plan B, follow-up handling, shopping-list builder, and preferences store. Clear boundaries let five people work in parallel and keep the single-client rule (NFR-1.4).
- [ ] Units Generation - **EXECUTE**
  - **Rationale**: The system needs to be split into units the team can build in order (Generator phase before Planner phase, per the story labels) and divide between members. README and Q22 require the units of work to be approved at the end of this milestone.

**Milestone stop (Q22)**: this workflow stops after Units Generation is approved. Construction begins in a later session.

### 🟢 CONSTRUCTION PHASE (later session, per unit)
- [ ] Functional Design - **EXECUTE**
  - **Rationale**: New data models and detailed business rules: whole-set time limit, per-dish calorie ranges, dietary check including hidden allergen sources (US-PLB-03), Plan B labeling, duplicate handling, shopping-list combination and "already have" marking. Also where testable properties are identified (PBT-01, advisory under Partial mode) to support the blocking PBT-02 / PBT-03 rules.
- [ ] NFR Requirements - **EXECUTE** (minimal depth)
  - **Rationale**: Records tech-stack decisions including the PBT framework (**PBT-09 is blocking**: Hypothesis must be documented here), plus privacy, prompt-injection, cost, logging, and coverage requirements per unit. Most of the stack is already fixed, so depth stays minimal.
- [ ] NFR Design - **EXECUTE** (minimal depth)
  - **Rationale**: Turns the NFRs into concrete patterns: one-retry wrapper in `llm_client`, revision-loop cap, input-length validation, data-not-instructions prompt structure, log redaction, EXIF stripping, and the fake LLM client for tests.
- [ ] Infrastructure Design - **SKIP**
  - **Rationale**: The app runs locally only (NFR-7). No cloud resources, containers, or deployment architecture. The only external service is the Anthropic API.
- [ ] Code Generation - **EXECUTE** (ALWAYS)
  - **Rationale**: Implementation planning and code generation, including example-based and property-based tests (PBT-02, PBT-03, PBT-07, PBT-08 blocking).
- [ ] Build and Test - **EXECUTE** (ALWAYS)
  - **Rationale**: Build, test, coverage, live receipt test, and calorie spot-check instructions; PBT seed logging (PBT-08).

### 🟡 OPERATIONS PHASE
- [ ] Operations - **PLACEHOLDER**
  - **Rationale**: Future deployment and monitoring workflows; not needed for a local MVP.

---

## Estimated Timeline

- **Total stages**: 14 (11 completed or to execute; 2 skipped: Reverse Engineering, Infrastructure Design; 1 placeholder: Operations)
- **Remaining stages this milestone**: Application Design, Units Generation (target: complete by 2026-11-26, before the next team meeting)
- ~~**Construction (later session)**: about 2026-11-27 to 2026-12-12~~ ~~**[R2]** about 2026-12-06 to 2026-12-13~~ **[R3]** Not started as planned. Re-planned (R3-Q4 A): 2026-12-14 evening to 2026-12-15 night, units in sequence; exact windows in `unit-of-work.md` Section 7
- **Build and Test**: about ~~2026-12-12~~ ~~**[R2]** 2026-12-14 to 2026-12-15~~ **[R3]** 2026-12-16 until 6 PM ET
- **Final deadline**: 2026-12-16 **[R3]** 11:59 PM ET (buffer from 6 PM)

These dates are estimates based on the December 16 deadline and the team's Tuesday / Thursday meetings.

---

## Success Criteria

- **Primary goal**: A local Streamlit app where international students turn receipts ~~**[R2]** and ingredient photos~~ **[R3]** into checked recipe plans (Generator) and meal ideas into combined shopping lists (Planner), with dietary preferences never relaxed.
- **Key deliverables**:
  - This milestone: approved requirements, user stories, execution plan, application design, and units of work
  - Final: working app in `src/receiptchef/`, tests in `tests/`, `data/reference_recipes.json`, build and test instructions
- **Quality gates**:
  - All **[R3]** 34 active stories' acceptance criteria pass (the Could story US-TRU-04 and "(Could)" scenarios only if their slot is reached) (automated where possible; manual for UI flows)
  - Journeys A-D run end to end as demo scripts
  - At least 80% line coverage (excluding UI), ruff and mypy clean **[R3]** (coverage may be lowered if the schedule slips, R3-Q5 A; dietary-safety, calorie-total, and blocking PBT tests always kept)
  - PBT for round-trips and invariants with Hypothesis, seeds logged
  - Manual quality checklist (QC-1 to **[R3]** QC-13) recorded for the fixture receipts (at least 3)
  - ~~**[R2]** Live photo report~~ **[R3]** cut
  - No real API calls in unit tests

---

## Extension Compliance (Workflow Planning)

| Extension | Status | Notes |
|---|---|---|
| Security Baseline | Disabled | Skipped (Q23) |
| Resiliency Baseline | Disabled | Skipped (Q24) |
| Property-Based Testing (Partial) | No rules apply at this stage (N/A) | Plan schedules PBT-09 in NFR Requirements, PBT-02 / 03 / 07 / 08 in Code Generation, and PBT-08 in Build and Test |

---

## [R2] Revision 2 Re-check (2026-12-05)

**Trigger**: ingredient-photo recognition added (TA feedback; requirements Revision 2 and stories Revision 2 approved).

| Item | Result |
|---|---|
| Stages to execute | **Unchanged**: Application Design (revise), Units Generation (revise), then per unit: Functional Design, NFR Requirements (minimal), NFR Design (minimal), Code Generation; Build and Test |
| Stages to skip | **Unchanged**: Reverse Engineering (greenfield; no code exists yet), Infrastructure Design (still local-only; Claude vision is the same Anthropic API, no new service) |
| Milestone stop | **Unchanged** (Q22): stop after the Units Generation revision is approved; Construction in a later session |
| Change impact | Generator intake only: upload UI, extraction service and prompts, extracted-item model, review table, image prep (shared), tests and fixtures. Recipe pipeline, follow-up, and Planner are unaffected because they use the confirmed list regardless of its source |
| Risk | Still **Medium**. New risk: photo recognition accuracy is unknown until the live photo report (NFR-5.10). Mitigation: photo work is Should and cut first (CR-CQ4: A); the receipt-only flow and Journey B fallback stay complete on their own |
| Timeline | 11 days to the 2026-12-16 deadline and Construction not started; windows re-planned in the Units revision (CR-Q18: A) |
| Testing | Adds 6 photo fixtures, photo live report, QC-14 to QC-16, new PBT candidate properties (NFR-6.3) |
| Extensions | Security Baseline and Resiliency Baseline disabled (skipped). PBT Partial: N/A at this stage |

**Text alternative of the updated flow** (the Mermaid diagram above is unchanged in shape): Workspace Detection (completed) -> Reverse Engineering (skipped) -> Requirements Analysis (completed; Revision 2 approved) -> User Stories (completed; Revision 2 approved) -> Workflow Planning (Revision 2 re-check) -> Application Design (revise) -> Units Generation (revise) -> **milestone stop** -> later session: Functional Design, NFR Requirements, NFR Design (per unit), Infrastructure Design (skip), Code Generation and Build and Test -> Operations (placeholder).

---

## [R3] Revision 3 Re-check (2026-12-14)

**Trigger**: photo part of U2 cut (cut point passed); prototype treated as reference only; Construction re-planned for 2026-12-16 11:59 PM ET (R3-Q1 to R3-Q13).

| Item | Result |
|---|---|
| Stages to execute | **Unchanged**: per unit Functional Design, NFR Requirements (minimal), NFR Design (minimal), Code Generation; then Build and Test |
| Stages to skip | **Unchanged**: Reverse Engineering (the prototype is reference only, not an existing system to analyze; D-15 records what is reused), Infrastructure Design (local only) |
| **Gating (R3-Q1 A)** | **Changed**: per unit, **Gate 1** approves Functional Design, NFR Requirements, NFR Design (all minimal depth, each with its own files) and the Code Generation plan together; **Gate 2** approves the generated code. Each gate uses the standard 2-option message (Request Changes / Continue). About 10 unit gates, plus 2 for the Could slot and 1 for Build and Test |
| Build mode (R3-Q2 A, R3-Q3 A) | One session, units in sequence (U1, U2, U3, U4, U5, then the U1 Could slot); Shuyi approves every gate |
| Standing rules (user, 2026-12-14) | Every document update is checked for impact on `requirements.md` and `stories.md`, and the user is asked if it has any; design decisions made during Code Generation are written into the docs before more code is generated |
| Change impact | Generator intake narrowed to receipts (U2); two Could additions from the prototype (icons in U3 / U5, sample mode in U1 Could slot); recipe pipeline, follow-up, and Planner unaffected |
| Risk | **Medium-High** for schedule (about 54 hours for all Construction and Build and Test), Medium for product. Mitigations: minimal-depth design, 2 gates per unit, one driver, Could items last, slip rule reduces test depth before features (R3-Q5 A), 6-hour buffer |
| Timeline | U1 Dec 14 evening; U2 and U3 Dec 15 morning to early afternoon; U4, U5, Could slot Dec 15 afternoon and evening; Build and Test Dec 16 until 6 PM; buffer to 11:59 PM (`unit-of-work.md` Section 7) |
| Testing | Receipt fixtures reduced to at least 3 (R3-Q12 B); photo fixtures, live photo report, QC-14 to QC-16 cut; NFR-5.11 added (Could) |
| Extensions | Security Baseline and Resiliency Baseline disabled (skipped). PBT Partial: N/A at this stage; PBT-09 is recorded in U1 NFR Requirements (Gate 1) |

**Text alternative of the updated flow** (the Mermaid diagram above is unchanged in shape): Inception complete (Revision 3) -> for each unit in order U1, U2, U3, U4, U5 (then the U1 Could slot if time allows): Gate 1 (Functional Design + NFR Requirements + NFR Design + Code Generation plan) -> Gate 2 (Code Generation) -> Build and Test -> Operations (placeholder).
