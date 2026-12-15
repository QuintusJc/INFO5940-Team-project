# U1 Foundation - Frontend Components

**Unit**: U1 Foundation | **Date**: 2026-12-14 | **UI**: Streamlit (`st.navigation`)

---

## 1. Component Hierarchy

```text
app.py (C-01)
+-- banner (top of every page; wordmark font, kitchen art, tagline)      BR-S5
+-- setup message (no API key; replaces navigation)                       BR-S1
+-- st.navigation
    +-- Onboarding page   ui/pages/onboarding.py (C-02)  [only page when preferences missing/corrupt]
    +-- Generator page    ui/pages/generator.py  (placeholder; U2 owns)  [default]
    +-- Planner page      ui/pages/planner.py    (placeholder; U5 owns)
    +-- Settings page     ui/pages/settings.py   (C-05)
ui/widgets/notices.py (C-06): allergen_notice, calorie_notice, progress, model_error
ui/widgets/dietary_form.py (new U1 helper, shared by Onboarding and Settings)
```

**U1-D14**: the dietary form used by Onboarding and Settings is one widget, `dietary_form.render(current: DietaryPreferences | None, key: str) -> DietaryFormAction | None` (`DietaryFormAction` = which button was clicked plus the entered values). It is UI-only and does not change any requirement.

## 2. Pages

### Onboarding (US-ONB-01, US-ONB-02 Scenario 4)

| Element | Content / behaviour |
|---|---|
| Heading | "Welcome to ReceiptChef" |
| Explanation | Two short lines: Generator turns 1 to 3 grocery receipts into a checked meal plan; Planner turns a meal idea into a combined shopping list |
| Could-not-load message | Shown above the form when the file was corrupt (BR-P7), `st.warning` |
| Dietary form | 11 checkboxes in two columns with the labels below; "Other restrictions" `st.text_area(max_chars=200)` (Streamlit shows the counter) |
| Buttons | "Save", "I have none", "Skip" (BR-P2) |
| Notice | `notices.allergen_notice()` |

Checkbox labels: Peanuts, Tree nuts, Dairy, Eggs, Gluten, Shellfish, Vegetarian, Vegan, Halal, No pork, No beef.

### Settings (US-ONB-03)

| Element | Content / behaviour |
|---|---|
| Heading | "Settings" |
| Current state line | "Saved preferences: Peanuts, Halal" / "You said you have no dietary restrictions." / "You skipped this step." |
| Dietary form | Pre-filled; button "Save changes" |
| Old-plan note | `st.info` when BR-P9 applies |
| Clear | "Clear preferences" -> "Yes, delete my preferences" and "Cancel" (BR-P8) |

### Generator and Planner placeholders (U1-D11)

Heading and one line: "This part of ReceiptChef is being built." Replaced by U2 and U5.

## 3. Setup Message (US-TRU-01)

`st.error` heading "ReceiptChef needs an Anthropic API key" and these steps:
1. Copy `.env.example` to `.env` in the project folder.
2. Put your key after `ANTHROPIC_API_KEY=`.
3. Restart the app with `uv run streamlit run src/receiptchef/app.py`.

No model call is made, and the key value (if a placeholder was found) is never echoed.

## 4. Notices (C-06)

| Function | Text / behaviour |
|---|---|
| `allergen_notice()` | "ReceiptChef cannot guarantee that recipes are free of allergens and does not give medical advice. Always check ingredient labels." (FR-1.9, NFR-4.4) |
| `calorie_notice()` | "Calories are approximate estimates." (NFR-4.3) |
| `progress(label)` | Context manager around `st.spinner(label)` (FR-10.3) |
| `model_error(error_kind) -> bool` | `st.error` with the message below and a "Try again" button; returns `True` when clicked (BR-E2) |

| `error_kind` | Message |
|---|---|
| `network`, `timeout`, `server`, `api_error` | "We couldn't reach the AI service. Your work is saved. Please try again." |
| `rate_limit` | "The AI service is busy right now. Wait a moment, then try again." |
| `auth` | "The API key was not accepted. Check `ANTHROPIC_API_KEY` in your `.env` file, then restart the app." (no "Try again" button) |
| `validation`, `max_tokens`, `refusal` | "The AI service returned an answer we couldn't use. Please try again." |
| `sample_mode` | "This action needs the AI service and is not available in sample mode." (Could slot; no button) |

## 5. Interaction and Test Notes

- Widget keys are fixed strings per page (for example `onboarding_save`), so tests with Streamlit `AppTest` can find them (**U1-D15**: UI smoke tests use `streamlit.testing.v1.AppTest`; they are outside the coverage target, NFR-5.1).
- All user-visible text is English, plain language (NFR-4.1, NFR-4.2).
