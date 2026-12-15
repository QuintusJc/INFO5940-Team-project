"""Recipe preferences form (C-06; BR-F1 to BR-F4, US-GEN-01). U5-D9: the Planner uses it with
`key_prefix="planner_pref"`; the Generator keeps the U3 keys."""

from __future__ import annotations

import streamlit as st

from receiptchef.domain.models import CalorieRange, Cuisine, RecipePreferences

DEFAULT = RecipePreferences(
    dish_count=2,
    max_total_minutes=30,
    calorie_range=CalorieRange.NO_PREFERENCE,
    cuisine=Cuisine.NO_PREFERENCE,
)
DISH_COUNTS = [1, 2, 3]
MINUTES = [15, 30, 45, 60]
CALORIE_LABELS: dict[CalorieRange, str] = {
    CalorieRange.BELOW_400: "Below 400",
    CalorieRange.FROM_400_TO_600: "400-below 600",
    CalorieRange.FROM_600_TO_800: "600-800 kcal",
    CalorieRange.NO_PREFERENCE: "No preference",
}
CUISINE_LABELS: dict[Cuisine, str] = {
    Cuisine.CHINESE: "Chinese",
    Cuisine.ITALIAN: "Italian",
    Cuisine.MEXICAN: "Mexican",
    Cuisine.NO_PREFERENCE: "No preference",
}
TIME_HELP = "Time is for cooking the whole set of dishes."
CALORIE_HELP = "Calories are per dish, for all the quantities in the recipe, not per person."
FREE_TEXT_NOTE = "Other restrictions you typed are checked by AI only."


def render(
    current: RecipePreferences | None,
    free_text: bool = False,
    key_prefix: str = "pref",
    submit_label: str = "Suggest recipes",
    disabled: bool = False,
) -> RecipePreferences | None:
    """Return the choices when the submit button is clicked, else None."""
    start = current or DEFAULT
    p = key_prefix
    form_key = "recipe_preferences_form" if p == "pref" else f"{p}_form"
    submit_key = "suggest_recipes_button" if p == "pref" else f"{p}_submit"
    with st.form(form_key, border=True):
        dishes = st.radio(
            "Number of dishes",
            DISH_COUNTS,
            index=DISH_COUNTS.index(start.dish_count),
            horizontal=True,
            key=f"{p}_dishes",
        )
        minutes = st.radio(
            "Maximum total time",
            MINUTES,
            index=MINUTES.index(start.max_total_minutes),
            format_func=lambda m: f"{m} minutes",
            horizontal=True,
            key=f"{p}_minutes",
        )
        st.caption(TIME_HELP)
        calories = st.radio(
            "Calories per dish",
            list(CalorieRange),
            index=list(CalorieRange).index(start.calorie_range),
            format_func=lambda c: CALORIE_LABELS[c],
            horizontal=True,
            key=f"{p}_calories",
        )
        st.caption(CALORIE_HELP)
        cuisine = st.radio(
            "Cuisine",
            list(Cuisine),
            index=list(Cuisine).index(start.cuisine),
            format_func=lambda c: CUISINE_LABELS[c],
            horizontal=True,
            key=f"{p}_cuisine",
        )
        if free_text:  # BR-F4
            st.caption(FREE_TEXT_NOTE)
        submitted = st.form_submit_button(
            submit_label, type="primary", key=submit_key, disabled=disabled
        )
    if not submitted:
        return None
    return RecipePreferences.model_validate(
        {
            "dish_count": dishes if dishes is not None else start.dish_count,
            "max_total_minutes": minutes if minutes is not None else start.max_total_minutes,
            "calorie_range": calories if calories is not None else start.calorie_range,
            "cuisine": cuisine if cuisine is not None else start.cuisine,
        }
    )
