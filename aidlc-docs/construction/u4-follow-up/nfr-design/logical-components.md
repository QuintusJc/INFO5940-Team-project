# U4 Follow-Up - Logical Components

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Unit**: U4 Follow-Up | **Date**: 2026-12-15

## 1. Files Created or Changed by U4

| File | Component | New / changed | Contents |
|---|---|---|---|
| `src/receiptchef/domain/followup.py` | C-10 (domain part) | New | `FollowUpContext`, `DishAdditional`, `change_text`, `drop_dishes`, `validate_action` |
| `src/receiptchef/domain/shopping.py` | C-20 | New (U5 owns later) | `additional_items` |
| `src/receiptchef/domain/models.py`, `domain/results.py` | C-13, C-14 | Changed (additive) | `FollowUpAction.drop_dish_indexes`; `FollowUpResult.additional`, `error_kind` |
| `src/receiptchef/services/prompts.py` | C-12 | Changed | `ExplanationSchema`, `ChatReplySchema`, `explain_prompt`, `chat_prompt` |
| `src/receiptchef/services/followup_service.py` | C-10 | New | `FollowUpService.handle_action`, `handle_chat` |
| `src/receiptchef/services/registry.py` | - | Changed | `Services.followup` |
| `src/receiptchef/ui/session.py` | C-07 | Changed (additive) | explanations, follow-up notice, pending follow-up |
| `src/receiptchef/ui/widgets/followup_panel.py` | C-06 | New | Panel (frontend-components Section 2) |
| `src/receiptchef/ui/widgets/plan_view.py` | C-06 | Changed (optional argument) | Explanations under steps |
| `src/receiptchef/ui/pages/generator.py` | C-03 | Changed (new section 6) | Panel wiring |
| `tests/strategies.py`, `tests/test_u4_*.py` | tests | New / changed | |

## 2. Dependencies

```text
ui/pages/generator.py --> ui/widgets/followup_panel.py --> domain/followup.py
                      --> services/followup_service.py
services/followup_service.py --> services/recipe_pipeline.py (U3), services/prompts.py,
                                 domain/followup.py, domain/shopping.py, domain/checks.py,
                                 domain/calories.py, domain/dietary.py,
                                 infra/llm_client.py (protocol), infra/logging_setup.py
```

Text alternative: the Generator page uses the follow-up panel and the follow-up service. The service uses the U3 pipeline, prompts, the follow-up and shopping domain functions, the U3 checks, calories and dietary matcher, the client protocol and logging. Domain imports no infra, service or UI code.
