# U1 Could Slot (Sample Mode) - Business Logic Model

**Stage**: CONSTRUCTION - Functional Design (minimal) | **Date**: 2026-12-15

## 1. App Start

```text
settings = load_settings(); store = SessionStore()
if store.sample_mode():
    banner + "Sample - saved example data"
    services = sample_services()          # SampleLLMClient(load_sample_responses()), cached by mode
elif no API key:
    setup message + "Try sample mode" -> set_sample_mode(True), clear session, rerun   # BR-S1
    stop
preferences -> onboarding or pages (unchanged)
```

## 2. Sample Journey A

```text
Generator: "Use the sample receipt" -> extraction.extract([placeholder])   # recorded receipt
-> review 3 unclear lines -> confirm -> preferences -> pipeline.run()     # recorded plan, real checks
-> conflict? pipeline ends no_safe_plan -> "The sample plan does not fit your saved preferences"
-> follow-ups: only "What else do I need to buy?"; "Make a shopping list" -> Planner (no call)
```

## 3. Turn Off

Settings toggle off -> clear session (BR-S3) -> rerun -> normal flow (or the setup message without a key).
