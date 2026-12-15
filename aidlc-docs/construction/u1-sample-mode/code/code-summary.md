# U1 Could Slot (Sample Mode) - Code Summary

**Stage**: CONSTRUCTION - Code Generation, Part 2 | **Unit**: U1 Could slot - sample mode | **Date**: 2026-12-15
**Plan**: `aidlc-docs/construction/plans/u1-sample-mode-code-generation-plan.md` (10/10 steps)
**Gate 1 answer**: Q1 A (preference form stays usable; other choices give Plan B)
**Decisions**: S-D1 to S-D8 (Functional Design); no new decisions while coding. `component-methods.md` rows added (including the S-D1 key name).

## Files

| File | New / changed | Contents |
|---|---|---|
| `data/sample/journey_a.json` | New | Recorded 13-line Wegmans receipt (3 unclear) and the 2-dish plan, converted from prototype snapshot `e797206` |
| `src/receiptchef/infra/sample_llm_client.py` | New | `SampleResponses`, `SampleLLMClient` |
| `src/receiptchef/infra/data_loader.py` | Changed (additive) | `load_sample_responses`, `placeholder_image` |
| `src/receiptchef/ui/session.py` | Changed (additive) | `sample_mode` / `set_sample_mode` |
| `src/receiptchef/ui/session_reset.py` | New | `clear_work`, `set_sample_mode` (logs `sample_mode_on/off`) |
| `src/receiptchef/app.py` | Changed | "Try sample mode" in the setup message; sample services cached apart; label on every page |
| `src/receiptchef/ui/widgets/notices.py` | Changed (additive) | `sample_banner()` |
| `src/receiptchef/ui/pages/settings.py` | Changed (new section) | "Sample mode" toggle |
| `src/receiptchef/ui/pages/generator.py` | Changed (new sections) | Sample receipt button, preferences caption, "does not fit" text |
| `src/receiptchef/ui/widgets/followup_panel.py`, `followup_section.py` | Changed | `sample_mode`: only "What else do I need to buy?" enabled, chat disabled, caption |
| `src/receiptchef/ui/pages/planner.py` | Changed | Description and "Suggest dishes" disabled with caption in sample mode |
| `tests/test_u1_sample_client.py`, `tests/test_u1_sample_mode.py` | New | See below |

## Tests and Quality Gates (2026-12-15)

- ruff check, ruff format (src, tests): pass. mypy strict: pass (50 files).
- pytest: **421 passed**, 4 deselected (live); coverage **99%** (`sample_llm_client.py`, `data_loader.py` 100%). Layer rules pass (infra imports no service code).
- Headless start: health 200.
- TP-S-1 (NFR-5.11: recordings validate; the plan passes the checks with no restrictions, 1 call), TP-S-2, TP-S-3 (for any saved preferences a shown sample plan has no dietary conflict).
- US-TRU-04: Scenario 1 and 3 (full app, no key: setup offer, label on every page, plan shown), Scenario 2 (Settings toggle; full app with a key and sample mode never builds the Anthropic client: `anthropic.Anthropic` and `AnthropicLLMClient` patched to fail), Scenario 4 ("no beef": plan withheld after 3 sample calls, "does not fit" text), Scenario 5 (disabled buttons, chat and Planner description; "What else" and "Make a shopping list" work, list = soy sauce, cooking oil, rice), Scenario 6 (toggle clears the work; dietary preferences stay).
- No live run (sample mode makes no API calls).

## Requirements and Stories Impact

None. US-TRU-04 and FR-10.5 are built as written.
