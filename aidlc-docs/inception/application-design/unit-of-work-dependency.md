# ReceiptChef - Unit of Work Dependencies

**[R2] Revision 2 (2026-12-05)**: U2 renamed Ingredient Intake; U4 and U5 now built in parallel (CR-Q18 A), so U5's dependency on U4 becomes integration-only; photo fixtures gate added. Changed text marked **[R2]**.
**[R3] Revision 3 (2026-12-14)**: U2 renamed Receipt Intake (photo part cut); units built **one after another** in one session (R3-Q2 A): U1, U2, U3, U4, U5, then the U1 Could slot (sample mode). Dependency directions are unchanged; photo gates removed. Changed text marked **[R3]**.

## 1. Dependency Matrix

Rows depend on columns. **Build** = must exist before the row unit's Code Generation. **Integration** = needed only to run the end-to-end journey; the row unit can be built and tested without it (using fakes or samples).

| Unit | U1 Foundation | U2 Receipt Intake | U3 Recipe Engine | U4 Follow-Up | U5 Planner |
|---|---|---|---|---|---|
| **U1 Foundation** | - | | | | |
| **U2 Receipt Intake** | Build | - | | | |
| **U3 Recipe Engine** | Build | Integration (confirmed list; sample list used until ready) | - | | |
| **U4 Follow-Up** | Build | Integration | Build (RecipePipeline, plan view) | - | |
| **U5 Planner** | Build | Integration (Generator handoff) | Build (RecipePipeline, plan view, **[R3]** icon widget) | **[R3]** Build (U4 is finished first now: follow-up panel and `shopping.py` with `additional_items`) | - |
| **[R3] U1 Could slot** (sample mode) | Build | Build (extraction path it replays) | Build (pipeline and checks it replays) | Build (panel actions it disables) | Build (Planner request it disables) |

No cycles: every dependency points to a unit earlier in the build order.

## 2. Build Sequence (Q2 A; **[R3]** updated for R3-Q2 A and R3-Q4 A)

```mermaid
flowchart LR
    U1["U1 Foundation"]
    U2["U2 Receipt Intake"]
    U3["U3 Recipe Engine"]
    U4["U4 Follow-Up"]
    U5["U5 Planner"]
    CS["U1 Could slot<br/>sample mode"]
    BT["Build and Test"]

    U1 --> U2
    U2 --> U3
    U3 --> U4
    U4 --> U5
    U5 -. "if time allows" .-> CS
    U5 --> BT
    CS -. "optional" .-> BT

    style U1 fill:#4CAF50,stroke:#1B5E20,stroke-width:2px,color:#fff
    style U2 fill:#FFA726,stroke:#E65100,stroke-width:2px,color:#000
    style U3 fill:#FFA726,stroke:#E65100,stroke-width:2px,color:#000
    style U4 fill:#90CAF9,stroke:#0D47A1,stroke-width:2px,color:#000
    style U5 fill:#CE93D8,stroke:#6A1B9A,stroke-width:2px,color:#000
    style CS fill:#FFF59D,stroke:#F57F17,stroke-width:2px,stroke-dasharray: 5 5,color:#000
    style BT fill:#BDBDBD,stroke:#424242,stroke-width:2px,color:#000
```

**Text alternative**: **[R3]** One session builds the units in sequence: U1, then U2, U3, U4, and U5. After U5, the U1 Could slot (sample mode) runs only if time allows (dotted links). Build and Test runs after U5, including the Could slot if it was built. ~~**[R2]** U2 and U3 in parallel; U4 and U5 in parallel; photo part after the receipt part inside U2.~~ The integration-only dependencies in Section 1 still let each unit be tested with fakes and samples.

## 3. Shared Resources and Interfaces Between Units

| Interface | Provider | Consumers | Type |
|---|---|---|---|
| Domain models and result objects | U1 | All | Python classes (Pydantic) |
| `LLMClient` protocol, `FakeLLMClient` | U1 | U2, U3, U4 | Protocol, test fake |
| SessionStore | U1 | U2, U3, U4, U5 | Class |
| PreferencesStore, `DietaryPreferences` | U1 | U3 (via request), U5 | Class, model |
| `ConfirmedIngredientList` | U2 | U3, U4, U5 | Model in SessionStore |
| **[R3]** `match_icon`, `ingredient_icon.icon_html`, icon catalog (Could) | U3 | U5 | Pure function, widget, data |
| **[R3]** `SampleLLMClient` (Could) | U1 Could slot | App shell only | Class implementing `LLMClient` |
| `RecipePipeline.run(PlanRequest) -> PipelineResult` | U3 | U4, U5 | Service method |
| `plan_view.render(...)` | U3 | U4, U5 | Widget |
| `followup_panel.render(...)` | U4 | U5 (**[R3]** during U5 Code Generation) | Widget |
| `domain.shopping.additional_items(plan)` | U4 (**[R3]** creates U5's file) | U4, U5 | Pure function |
| `services/prompts.py` | U3 (owner) | U2 (**[R3]** receipt extraction prompt and schema), U4 add functions | Module |
| `ui/widgets/notices.py` | U1 (owner) | **[R3]** U1 Could slot adds `sample_banner` (photo reminder removed) | Widget |
| `ui/pages/generator.py` | U2 (owner) | U3, U4, **[R3]** U1 Could slot add sections | Page |

All communication is in-process Python calls inside one Streamlit app; there are no network interfaces between units.

## 4. Gates That Affect Ordering

| Gate | Affects | Effect |
|---|---|---|
| Owners agreed at Thursday meeting | All units | **[R2]** Cleared: owners recorded 2026-12-05 |
| Receipt fixtures collected and blurred **[R3]** (Wegmans + at least 2 more, by 2026-12-15 noon; **[S4]** delivered as 3 Wegmans receipts with store-masked card numbers, NFR-5.5 [B&T]) | U2 | **[R3]** U2 code may be generated before; the live receipt test and U2 Gate 2 wait |
| ~~**[R2]** 6 photo fixtures; photo cut decision~~ | - | **[R3]** Cut / applied 2026-12-14 |
| `dietary_terms.json` **[R3]** drafted by AI, then reviewed and corrected by the team (R3-Q13 B) | U3 | Dietary-check code generation waits for the review; other U3 steps may proceed; the draft is not used before review |
| Team review of `reference_recipes.json` | U3 | U3 not marked complete until reviewed |

## 5. Parallel Work Guidance

**[R3]** Units are now built one after another in one session (R3-Q2 A), so the Revision 2 parallel guidance applies only where noted:

- **Shared files**: U2 owns `ui/pages/generator.py` and U3 owns `services/prompts.py`; later units add new sections or functions only (shared-file rule in `unit-of-work.md` Section 3).
- **U3 tests**: use a sample `ConfirmedIngredientList` fixture in ~~`tests/u3_recipe_engine/`~~ **[S4]** `tests/u3_data.py` (**[R3]** including peanuts for Journey B), so U3 tests do not depend on U2 internals.
- **U4 before U5**: U4 creates `domain/shopping.py` with `additional_items`; U5 owns the file and adds the rest, and adds `followup_panel.render(...)` to the Planner page in its own Code Generation.
- **Model changes**: any change to an existing field in `models.py` or `results.py` needs a note in the changing unit's Functional Design (Q4 A); **[R3]** Shuyi approves for the team (R3-Q3 A), and the standing rule applies: check whether `requirements.md` and `stories.md` are affected and ask the user if they are.
