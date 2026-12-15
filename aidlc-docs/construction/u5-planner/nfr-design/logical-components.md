# U5 Planner - Logical Components

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Unit**: U5 Planner | **Date**: 2026-12-15

## 1. Files Created or Changed by U5

| File | Component | New / changed | Contents |
|---|---|---|---|
| `src/receiptchef/domain/shopping.py` | C-20 | Changed (U5 owns) | `parse_quantity`, `combine_quantities`, `shopping_key`, `build_shopping_list` |
| `src/receiptchef/services/planner_service.py` | C-11 | New | `PlannerState`, `PlannerService.propose`, `from_generator`, `shopping_list` |
| `src/receiptchef/services/registry.py` | - | Changed | `Services.planner` |
| `src/receiptchef/ui/plan_slot.py` | C-07 | New | `PlanSlot` |
| `src/receiptchef/ui/session.py` | C-07 | Changed (additive) | Planner-only keys |
| `src/receiptchef/ui/navigation.py` | C-01 helper | New | `register`, `go_to` |
| `src/receiptchef/ui/widgets/followup_section.py` | C-06 | New (moved from `generator.py`) | Section logic for both pages |
| `src/receiptchef/ui/widgets/followup_panel.py` | C-06 | Changed | `key_prefix` argument |
| `src/receiptchef/ui/widgets/shopping_list_view.py` | C-06 | New | Two-column list, marks, icons (Q2) |
| `src/receiptchef/ui/widgets/preference_form.py` | C-06 | Changed (optional arguments) | `key_prefix`, `submit_label`, `disabled` |
| `src/receiptchef/ui/pages/planner.py` | C-04 | Replaced | Planner page |
| `src/receiptchef/ui/pages/generator.py` | C-03 | Changed | Handoff buttons; section 6 via `followup_section` |
| `src/receiptchef/app.py` | C-01 | Changed | Registers pages for navigation |

## 2. Dependencies

```text
ui/pages/planner.py   --> ui/plan_slot.py, ui/widgets/{preference_form, plan_view,
                          followup_section, shopping_list_view}.py, services/planner_service.py
ui/pages/generator.py --> ui/widgets/followup_section.py, ui/navigation.py, services/planner_service.py
services/planner_service.py --> services/recipe_pipeline.py, domain/shopping.py
domain/shopping.py --> domain/ingredients.py (normalize_name, names_match), domain/followup.py
```

Text alternative: both pages use the shared follow-up section and the plan slot; the Planner page also uses the preference form, plan view and shopping list view and calls the planner service. The Generator page uses navigation and the planner service for the handoff. The planner service uses the U3 pipeline and the shopping functions, which use U2's name matching. Domain imports no infra, service or UI code.
