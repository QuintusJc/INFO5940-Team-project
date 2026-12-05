# ReceiptChef - Unit of Work Dependencies

**[R2] Revision 2 (2026-12-05)**: U2 renamed Ingredient Intake; U4 and U5 now built in parallel (CR-Q18 A), so U5's dependency on U4 becomes integration-only; photo fixtures gate added. Changed text marked **[R2]**.

## 1. Dependency Matrix

Rows depend on columns. **Build** = must exist before the row unit's Code Generation. **Integration** = needed only to run the end-to-end journey; the row unit can be built and tested without it (using fakes or samples).

| Unit | U1 Foundation | U2 Ingredient Intake | U3 Recipe Engine | U4 Follow-Up | U5 Planner |
|---|---|---|---|---|---|
| **U1 Foundation** | - | | | | |
| **U2 Ingredient Intake** | Build | - | | | |
| **U3 Recipe Engine** | Build | Integration (confirmed list; sample list used until ready) | - | | |
| **U4 Follow-Up** | Build | Integration | Build (RecipePipeline, plan view) | - | |
| **U5 Planner** | Build | Integration (Generator handoff) | Build (RecipePipeline, plan view) | **[R2]** Integration (follow-up panel added to the Planner page at the end; `additional_items` added by U4 to U5's `shopping.py`) | - |

No cycles: every dependency points to a unit earlier in the build order.

## 2. Build Sequence (Q2 A; **[R2]** updated for CR-Q18 A)

```mermaid
flowchart LR
    U1["U1 Foundation"]
    U2["U2 Ingredient Intake"]
    U3["U3 Recipe Engine"]
    U4["U4 Follow-Up"]
    U5["U5 Planner"]
    BT["Build and Test"]

    U1 --> U2
    U1 --> U3
    U2 -. "integration" .-> U3
    U3 --> U4
    U2 -. "integration" .-> U4
    U4 -. "integration" .-> U5
    U4 --> BT
    U3 --> U5
    U5 --> BT

    style U1 fill:#4CAF50,stroke:#1B5E20,stroke-width:2px,color:#fff
    style U2 fill:#FFA726,stroke:#E65100,stroke-width:2px,color:#000
    style U3 fill:#FFA726,stroke:#E65100,stroke-width:2px,color:#000
    style U4 fill:#90CAF9,stroke:#0D47A1,stroke-width:2px,color:#000
    style U5 fill:#CE93D8,stroke:#6A1B9A,stroke-width:2px,color:#000
    style BT fill:#BDBDBD,stroke:#424242,stroke-width:2px,color:#000
```

**Text alternative**: U1 is built first. U2 and U3 are then built in parallel; U3 uses a sample confirmed list until U2 provides the real one (dotted integration link). **[R2]** Inside U2, the receipt part is built before the photo part. U4 and U5 are then built in parallel after U3; U5 adds U4's follow-up panel at integration (dotted link). Build and Test runs after U4 and U5.

## 3. Shared Resources and Interfaces Between Units

| Interface | Provider | Consumers | Type |
|---|---|---|---|
| Domain models and result objects | U1 | All | Python classes (Pydantic) |
| `LLMClient` protocol, `FakeLLMClient` | U1 | U2, U3, U4 | Protocol, test fake |
| SessionStore | U1 | U2, U3, U4, U5 | Class |
| PreferencesStore, `DietaryPreferences` | U1 | U3 (via request), U5 | Class, model |
| `ConfirmedIngredientList` | U2 | U3, U4, U5 | Model in SessionStore |
| `RecipePipeline.run(PlanRequest) -> PipelineResult` | U3 | U4, U5 | Service method |
| `plan_view.render(...)` | U3 | U4, U5 | Widget |
| `followup_panel.render(...)` | U4 | U5 (at integration, **[R2]**) | Widget |
| `domain.shopping.additional_items(plan)` | U4 (adds to U5's file, **[R2]**) | U4, U5 | Pure function |
| `services/prompts.py` | U3 (owner) | U2 (**[R2]** receipt and photo extraction prompts), U4 add functions | Module |
| **[R2]** `ui/widgets/notices.py` | U1 (owner) | U2 adds `photo_framing_reminder` | Widget |
| `ui/pages/generator.py` | U2 (owner) | U3, U4 add sections | Page |

All communication is in-process Python calls inside one Streamlit app; there are no network interfaces between units.

## 4. Gates That Affect Ordering

| Gate | Affects | Effect |
|---|---|---|
| Owners agreed at Thursday meeting | All units | **[R2]** Cleared: owners recorded 2026-12-05 |
| Receipt fixtures collected and blurred | U2 | U2 Construction does not start until ready |
| **[R2]** 6 photo fixtures collected (collector still to be named) | U2 photo part | The photo part does not start until ready; the receipt part may proceed |
| **[R2]** Photo cut decision (end of 2026-12-11) | U2 photo part, Journey B | If the photo part is not passing, it is cut and Journey B uses its receipt fallback |
| Team `dietary_terms.json` written and reviewed | U3 | Dietary-check code generation waits; other U3 steps may proceed; no placeholder file |
| Team review of `reference_recipes.json` | U3 | U3 not marked complete until reviewed |

## 5. Parallel Work Guidance

- **U2 and U3 in parallel**: both add to `ui/pages/generator.py` and `services/prompts.py`. U2 owns the page; U3 owns prompts. Each adds new sections or functions only (shared-file rule in `unit-of-work.md` Section 3).
- **U3 before U2 is ready**: U3 tests and the Generator results section use a sample `ConfirmedIngredientList` fixture in `tests/u3_recipe_engine/` (**[R2]** including peanut butter for Journey B).
- **[R2] U4 and U5 in parallel**: U5 builds the Planner page without the follow-up panel and adds `followup_panel.render(...)` once U4 is done. U5 owns `domain/shopping.py`; U4 adds only `additional_items`.
- **Model changes**: any change to an existing field in `models.py` or `results.py` during parallel work needs a note in the changing unit's Functional Design and agreement from the other unit's owners (Q4 A).
