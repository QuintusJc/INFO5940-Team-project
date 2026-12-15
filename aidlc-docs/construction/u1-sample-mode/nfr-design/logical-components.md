# U1 Could Slot (Sample Mode) - Logical Components

**Stage**: CONSTRUCTION - NFR Design (minimal) | **Date**: 2026-12-15

| File | New / changed | Contents |
|---|---|---|
| `src/receiptchef/infra/sample_llm_client.py` | New | `SampleResponses`, `SampleLLMClient` |
| `src/receiptchef/infra/data_loader.py` | Changed | `SAMPLE_PATH`, `load_sample_responses()`, `placeholder_image()` |
| `data/sample/journey_a.json` | New | Recorded receipt and plan |
| `src/receiptchef/ui/session.py` | Changed (additive) | `sample_mode` / `set_sample_mode` |
| `src/receiptchef/ui/session_reset.py` | New | `clear_work(store)` |
| `src/receiptchef/app.py` | Changed | Setup offer, sample services, banner label |
| `src/receiptchef/ui/widgets/notices.py` | Changed (additive) | `sample_banner()` |
| `src/receiptchef/ui/pages/settings.py`, `generator.py`, `planner.py` | Changed (new sections) | Toggle, sample receipt, disabled controls |
| `src/receiptchef/ui/widgets/followup_panel.py`, `followup_section.py` | Changed | `sample_mode` argument |

```text
app.py --> infra/sample_llm_client.py --> domain (LLMResponse, ErrorKind)
       --> infra/data_loader.py (load_sample_responses, placeholder_image)
       --> services/registry.make_services(SampleLLMClient(...), ...)
pages  --> ui/session_reset.py, ui/widgets/notices.sample_banner
```

Text alternative: the app shell builds the normal services with the sample client, which uses only domain types; the data loader reads the recorded file and the placeholder image; pages use a shared reset helper and the banner label.
