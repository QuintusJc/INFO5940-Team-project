# U1 Could Slot (Sample Mode) - Frontend Components

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Date**: 2026-12-15

| Where | Change |
|---|---|
| `app.py` setup message | "Try sample mode" button (BR-S1) |
| `app.py` / every page | `notices.sample_banner()` label under the banner (BR-S14) |
| `ui/pages/settings.py` | New "Sample mode" section with a toggle (BR-S2, BR-S3) |
| `ui/pages/generator.py` section 1 | Sample receipt button instead of the uploader (BR-S8); section 4 caption (BR-S10); section 5 sample no-fit text (BR-S11) |
| `ui/widgets/followup_panel.py` | `sample_mode` argument: disabled buttons and chat, caption (BR-S12) |
| `ui/widgets/followup_section.py` | Passes `sample_mode` to the panel |
| `ui/pages/planner.py` | Description and "Suggest dishes" disabled with caption (BR-S13) |
| `ui/session_reset.py` (new) | `clear_work(store)` used by BR-S3 |

Tests (`AppTest`): from the setup message with no key (Scenario 1), Settings toggle (Scenario 2), banner on Generator, Planner and Settings (Scenario 3), no-beef user sees the no-fit text (Scenario 4), disabled controls and working "What else" and handoff (Scenario 5), turning off clears (Scenario 6); a full-app test confirms the Anthropic client is never constructed.
