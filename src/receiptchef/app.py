import base64
import hashlib
import json
import os
from html import escape
from pathlib import Path
from uuid import uuid4

import streamlit as st
from anthropic import APIError
from dotenv import load_dotenv
from PIL import Image
from pydantic import ValidationError

from kitchen import (
    RECEIPT_RECIPE, SAMPLE_GUESS, SAMPLE_PANTRY, SAMPLE_RECEIPT, SAMPLE_RECIPE, DishGuess, Receipt, Recipe,
    ask, closest_name, named, prepare_image,
)

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
st.set_page_config(page_title="ReceiptChef", page_icon="🍚")
ASSETS = Path(__file__).with_name("assets")


def kitchen_banner():
    font = base64.b64encode((ASSETS / "wordmark.woff2").read_bytes()).decode()
    art = base64.b64encode((ASSETS / "kitchen-art.webp").read_bytes()).decode()
    return f"""
    <style>
    @font-face {{font-family:KitchenDisplay;src:url(data:font/woff2;base64,{font});font-weight:100 900;}}
    {(ASSETS / "kitchen.css").read_text()}
    </style>
    <section class="rc-hero">
      <div class="intro"><h1>ReceiptChef</h1><p>Turn a dish photo into a grocery list, or find a recipe for what you bought.</p></div>
      <img alt="Pixel art of egg fried rice, a red apple, and green onions" src="data:image/webp;base64,{art}">
    </section>
    """


st.html(kitchen_banner())
api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
has_key = bool(api_key and api_key != "your_api_key_here")
if has_key:
    sample = st.toggle("Use the saved samples", value=False)
else:
    sample = True


def attempt(action, label):
    try:
        with st.spinner(label):
            return action()
    except (APIError, ValidationError):
        st.error("The recipe service could not complete this step. Check your connection and model settings, then use the same button to retry.")
        return None


GROCERY_ICONS = {}
for asset in json.loads((ASSETS / "ingredient-catalog.json").read_text()):
    icon = ASSETS / "ingredients" / asset["file"]
    for name in [asset["label"], *asset["aliases"]]:
        GROCERY_ICONS[name.casefold()] = icon



def grocery_ticket(title, items, empty, key):
    with st.container(key=key):
        st.subheader(title)
        if not items:
            st.caption(empty)
            return
        rows = []
        for name, quantity in items:
            match = closest_name(name, GROCERY_ICONS)
            icon = GROCERY_ICONS[match] if match else ASSETS / "bag.webp"
            data = base64.b64encode(icon.read_bytes()).decode()
            rows.append(
                f'<li><img alt="" src="data:image/webp;base64,{data}">'
                f'<span><strong>{escape(name)}</strong><small>{escape(quantity)}</small></span></li>'
            )
        st.html('<ul class="rc-groceries">' + "".join(rows) + "</ul>")


def workflow(kind):
    dish_mode = kind == "dish"
    photo = None
    st.subheader("Upload a dish photo" if dish_mode else "Upload a grocery receipt")
    st.caption("Choose a clear photo of one prepared dish." if dish_mode else
               "Choose a clear photo of one itemized grocery receipt.")
    upload = st.file_uploader("Dish photo" if dish_mode else "Receipt photo",
                              type=["jpg", "jpeg", "png", "webp"], key=kind + "_upload",
                              max_upload_size=10, label_visibility="collapsed")
    if upload is None and not sample:
        st.session_state.pop(kind, None)
        return
    source = (sample, hashlib.sha256(upload.getbuffer()).hexdigest() if upload else None)
    if kind not in st.session_state or st.session_state[kind]["source"] != source:
        st.session_state[kind] = {"source": source, "id": uuid4().hex}
    state = st.session_state[kind]
    prefix = state["id"]
    if upload is not None:
        if "photo" not in state:
            try:
                state["photo"] = prepare_image(upload.getvalue())
            except (ValueError, OSError, Image.DecompressionBombError):
                st.error("Choose a readable JPEG, PNG, or WebP under 40 megapixels and up to 10 MB.")
                return
        photo = state["photo"]
        st.image(photo, caption="Your dish photo" if dish_mode else "Your receipt", width=320)
    if "review" not in state:
        if sample:
            st.caption(("Preview only. The walkthrough uses saved egg fried rice data." if dish_mode else
                        "Preview only. The walkthrough uses a saved Wegmans receipt.") if upload else
                       "Sample mode · Explore the saved recipe without sending a photo.")
            if not st.button("Try the egg fried rice sample" if dish_mode else "Try the Wegmans receipt sample",
                             key=prefix + "sample", type="primary"):
                return
            state["review"] = SAMPLE_GUESS if dish_mode else SAMPLE_RECEIPT
            st.rerun()
        elif st.button("Identify dish" if dish_mode else "Read food items", key=prefix + "read"):
            result = attempt(lambda: ask(
                DishGuess if dish_mode else Receipt,
                "Identify the prepared dish and visible ingredients. Omit hidden ingredients. Leave dish blank if unclear."
                if dish_mode else
                "Read food lines from the grocery receipt. Preserve each printed abbreviation and give its plain English ingredient. Flag guesses. Omit nonfood, payment and identifying details. Return no rows for unreadable or unrelated images.",
                photo=photo), "Reading your image…")
            if result is not None:
                state["review"] = result
        if "review" not in state:
            return

    if sample:
        st.caption("Egg fried rice sample · Ingredients and recipe come from the saved example." if dish_mode else
                   "Wegmans receipt sample · Grocery items and recipe come from the saved example.")
    review = state["review"]
    if dish_mode:
        if not review.dish:
            st.info("What dish is this? Enter its name to continue.")
        dish = st.text_input("Confirm or correct the dish name", review.dish, key=prefix + "name",
                             max_chars=100).strip()
        if review.visible:
            st.caption(("Visible in the sample · " if sample else "Identified in the photo · ") + ", ".join(review.visible))
        receipt = st.session_state.get("receipt", {})
        confirmed = receipt.get("confirmed", {}) if receipt.get("source", (None,))[0] == sample else {}
        pantry = confirmed.get("available")
        if pantry is None:
            pantry = SAMPLE_PANTRY if sample else []
        inputs = {"dish": dish, "visible": review.visible, "available": pantry}
        ready = bool(dish)
        if sample and not named(dish, [SAMPLE_RECIPE.dish]):
            st.caption("The saved sample covers egg fried rice. Use live mode for another dish.")
            ready = False
    else:
        st.subheader("Review your groceries")
        st.caption("Check uncertain names, remove anything used up, or add pantry items. Keep only ingredients you still have.")
        if not review.items:
            st.info("No food items found. Add ingredients below or try another receipt.")
        rows = st.data_editor(
            [r.model_dump() for r in review.items] or [{"entry": "", "ingredient": "", "uncertain": False}],
            column_config={"entry": "Receipt entry", "ingredient": st.column_config.TextColumn("Ingredient", max_chars=60),
                           "uncertain": st.column_config.CheckboxColumn("Uncertain match")},
            disabled=["entry", "uncertain"], num_rows="dynamic", hide_index=True, key=prefix + "items")
        names = [r["ingredient"].strip() for r in rows if (r.get("ingredient") or "").strip()]
        inputs = {"available": names}
        ready = 0 < len(names) <= 60
    if st.button("Make grocery list" if dish_mode else "Confirm groceries and suggest a dish",
                 disabled=not ready, type="primary", key=prefix + "generate"):
        task = ("Give a plausible recipe for the confirmed dish. Prefer exact names from the available groceries when they match a recipe ingredient. Otherwise reuse visible ingredient names when applicable."
                if dish_mode else
                "Suggest one dish using as many confirmed groceries as practical. Reuse their exact names when used. Include all extra ingredients. The user will check available amounts.")
        recipe = (SAMPLE_RECIPE if dish_mode else RECEIPT_RECIPE) if sample else attempt(lambda: ask(Recipe, task, inputs), "Preparing your recipe…")
        if recipe is not None:
            state.update(recipe=recipe, confirmed=inputs, version=uuid4().hex)
            st.rerun()
    if "recipe" not in state or inputs != state["confirmed"]:
        return
    recipe = state["recipe"]
    st.divider()
    st.header(recipe.dish)
    st.caption(f"{recipe.minutes} minutes · Quantities for this recipe")
    if dish_mode:
        if sample and "available" not in confirmed:
            st.caption("Already have starts with the sample receipt. Change any checkmark to match your kitchen.")
        elif pantry:
            st.caption("Already have starts with the groceries you confirmed from your receipt. Adjust the checkmarks if needed.")
        else:
            st.caption("Confirm groceries in the receipt tab to prefill this list, or check what you already have.")
        rows = [{"Owned": named(i.ingredient, pantry), "Ingredient": i.ingredient, "Quantity": i.quantity,
                 "Source": "Visible in photo" if named(i.ingredient, review.visible) else "Assumed for recipe"}
                for i in recipe.ingredients]
        edited = st.data_editor(rows, hide_index=True, key=state["version"] + "checklist",
                                column_config={"Owned": st.column_config.CheckboxColumn("Already have"),
                                               "Ingredient": st.column_config.TextColumn(required=True),
                                               "Quantity": st.column_config.TextColumn(required=True)},
                                disabled=["Source"])
        owned = [(row["Ingredient"], row["Quantity"]) for row in edited if row["Owned"]]
        missing = [(row["Ingredient"], row["Quantity"]) for row in edited if not row["Owned"]]
    else:
        owned = [(i.ingredient, i.quantity) for i in recipe.ingredients if named(i.ingredient, names)]
        missing = [(i.ingredient, i.quantity) for i in recipe.ingredients if not named(i.ingredient, names)]
        owned.extend((name, "Not needed for this dish") for name in dict.fromkeys(names)
                     if not named(name, [i.ingredient for i in recipe.ingredients]))
        st.caption("Based on the groceries you confirmed. Quantities show what the dish needs.")
    left, right = st.columns(2)
    with left:
        grocery_ticket("Already have", owned, "No ingredients confirmed yet.", kind + "_owned")
    with right:
        grocery_ticket("To buy", missing, "You have everything for this dish.", kind + "_ticket")
    st.subheader("Cooking steps")
    for n, step in enumerate(recipe.steps, 1):
        st.write(f"{n}. {step}")


dish_tab, receipt_tab = st.tabs(["Dish photo → Grocery list", "Grocery receipt → Recipe"])
with dish_tab:
    workflow("dish")
with receipt_tab:
    workflow("receipt")
