"""Generator page (C-03): upload receipts, review and confirm the ingredient list (U2);
recipe preferences and the plan (U3, sections 4-5); follow-ups (U4, section 6).

U4 design: aidlc-docs/construction/u4-follow-up/functional-design/ (business-logic-model.md
Section 3, BR-R1 to BR-R5, U4-D9, U4-D10, U4-D15).

U3 design: aidlc-docs/construction/u3-recipe-engine/functional-design/ (frontend-components.md,
business-logic-model.md Sections 1, 5, 6; BR-F, BR-G10, BR-P6).
Design: aidlc-docs/construction/u2-receipt-intake/functional-design/ (frontend-components.md,
business-logic-model.md Sections 1-5, business-rules.md BR-I, BR-R, BR-K, U2-D16).
"""

from __future__ import annotations

from typing import Any

import streamlit as st
from streamlit.runtime.uploaded_file_manager import UploadedFile

from receiptchef.domain.followup import CHAT_TURNS_SENT, FollowUpContext, new_preferences
from receiptchef.domain.ingredients import (
    ConfirmCheck,
    EditMessage,
    TableRow,
    apply_edits,
    confirm_check,
    pending_review_count,
    resolve_duplicate,
    to_confirmed,
)
from receiptchef.domain.models import (
    ChatTurn,
    DietaryPreferences,
    FollowUpAction,
    IngredientRow,
    PreparedImage,
    RecipePreferences,
)
from receiptchef.domain.requests import PlanRequest
from receiptchef.domain.results import (
    ExtractionResult,
    FollowUpResult,
    ImageExtraction,
    PipelineResult,
    PrepareResult,
)
from receiptchef.infra.image_prep import prepare_image
from receiptchef.services.registry import Services
from receiptchef.ui.session import SessionStore
from receiptchef.ui.widgets import (
    followup_panel,
    ingredient_table,
    notices,
    plan_view,
    preference_form,
)

MAX_RECEIPTS = 3
FILE_TYPES = ["jpg", "jpeg", "png", "webp"]
TOO_MANY_FILES = "You can upload at most three receipts. Only the first three are used."
REJECTED = {
    "too_large": "is larger than 10 MB. Please choose a smaller image.",
    "unsupported_type": "is not a JPEG, PNG or WebP image.",
    "unreadable": "could not be opened as an image.",
}
REEXTRACT_WARNING = "Extracting again replaces your list and your edits. Click again to continue."
NO_FOOD = "We didn't find any food on your receipts. You can add ingredients to the table yourself."
EDIT_MESSAGES: dict[EditMessage, str] = {
    "name_too_long": "Names can have at most 60 characters.",
    "name_blank": "To remove an item, delete its row.",
    "list_full": "The list can have at most 60 items.",
}
PANTRY_HINT = "Add items you already have, such as oil, salt, rice or soy sauce."
OLD_PLAN_NOTE = "Your current plan was made with your previous preferences."
FIRST_CALL = "Creating your plan..."

# UI-only state (widget versions and one-shot messages); business state lives in SessionStore.
_UPLOAD_VERSION = "rc_ui_upload_version"
_REPLACE_VERSION = "rc_ui_replace_version"
_TABLE_VERSION = "rc_ui_table_version"
_PREP_CACHE = "rc_ui_prep_cache"
_REEXTRACT_ARMED = "rc_ui_reextract_armed"
_EDIT_MESSAGES = "rc_ui_edit_messages"


def render(store: SessionStore, services: Services) -> None:
    st.title("Generator")
    _upload_section(store, services)
    extraction = store.extraction()
    if extraction is not None:
        _problems_section(store, services, extraction)
    if extraction is not None or store.rows():
        _review_section(store, extraction)
    if store.confirmed_list() is not None:  # BR-F5
        _preferences_section(store, services)
        _plan_section(store, services)
        _followup_section(store, services)


# --- helpers ---------------------------------------------------------------------------------


def _version(key: str) -> int:
    value: int = st.session_state.get(key, 0)
    return value


def _bump(key: str) -> None:
    st.session_state[key] = _version(key) + 1


def _safe(name: str) -> str:
    return name.replace("`", "'")


def _prepare(file: UploadedFile) -> PrepareResult:
    """Prepare each uploaded file once (BR-I2 to BR-I4); results stay in memory."""
    cache: dict[str, PrepareResult] = st.session_state.setdefault(_PREP_CACHE, {})
    result = cache.get(file.file_id)
    if result is None:
        result = prepare_image(file.getvalue())
        cache[file.file_id] = result
    return result


def _set_rows(store: SessionStore, rows: list[IngredientRow]) -> None:
    store.set_rows(rows)
    _bump(_TABLE_VERSION)


def _as_table(rows: list[IngredientRow]) -> list[TableRow]:
    return [TableRow(row_id=r.row_id, name=r.name, ok=not r.needs_review) for r in rows]


def _receipt_label(store: SessionStore, index: int) -> str:
    names = store.image_names()
    name = names[index] if index < len(names) else ""
    return f"Receipt {index + 1} (`{_safe(name)}`)" if name else f"Receipt {index + 1}"


# --- 1. Upload ---------------------------------------------------------------------------------


def _upload_section(store: SessionStore, services: Services) -> None:
    st.subheader("1. Upload receipts")
    files: list[UploadedFile] = (
        st.file_uploader(
            "Receipts",
            type=FILE_TYPES,
            accept_multiple_files=True,
            key=f"receipt_upload_{_version(_UPLOAD_VERSION)}",
            help="Up to three photos of grocery receipts: JPEG, PNG or WebP, 10 MB each.",
        )
        or []
    )
    if len(files) > MAX_RECEIPTS:  # BR-I1
        st.warning(TOO_MANY_FILES)
        files = files[:MAX_RECEIPTS]
    images: list[PreparedImage] = []
    names: list[str] = []
    for file in files:
        result = _prepare(file)
        if result.status == "ok" and result.image is not None:
            images.append(result.image)
            names.append(file.name)
        elif result.reason is not None:
            st.warning(f"`{_safe(file.name)}` {REJECTED[result.reason]}")
    current = {f.file_id for f in files}
    cache: dict[str, Any] = st.session_state.get(_PREP_CACHE, {})
    for file_id in [k for k in cache if k not in current]:
        del cache[file_id]

    confirmed = store.confirmed_list() is not None
    has_list = store.extraction() is not None
    left, right = st.columns([3, 1])
    if images and (not has_list or images != store.images()):
        label = "Extract again (replaces list)" if has_list else "Extract ingredients"
        clicked = left.button(label, key="extract_button", type="primary", disabled=confirmed)
        if confirmed:
            left.caption("Click Edit list below to change your receipts.")
        if clicked:
            if store.rows() and not st.session_state.get(_REEXTRACT_ARMED):  # BR-K6
                st.session_state[_REEXTRACT_ARMED] = True
            else:
                _run_extraction(store, services, images, names)
        if st.session_state.get(_REEXTRACT_ARMED):
            st.warning(REEXTRACT_WARNING)
    elif not images and not has_list:
        left.button("Extract ingredients", key="extract_button", type="primary", disabled=True)
    if (files or has_list) and right.button("Start over", key="start_over_button"):
        _start_over(store)


def _run_extraction(
    store: SessionStore, services: Services, images: list[PreparedImage], names: list[str]
) -> None:
    store.set_images(images)
    store.set_image_names(names)
    with st.status("Reading receipts...") as status:

        def on_progress(position: int, total: int) -> None:
            status.update(label=f"Reading receipt {position} of {total}")

        result = services.extraction.extract(images, on_progress=on_progress)
        status.update(label="Finished reading receipts", state="complete")
    store.set_extraction(result)  # stored before any message is drawn (FR-10.2)
    store.set_confirmed_list(None)
    st.session_state[_REEXTRACT_ARMED] = False
    _set_rows(store, result.rows)
    st.rerun()


def _start_over(store: SessionStore) -> None:
    store.set_images([])
    store.set_image_names([])
    store.set_extraction(None)
    store.set_rows([])
    store.set_confirmed_list(None)
    st.session_state[_REEXTRACT_ARMED] = False
    st.session_state[_PREP_CACHE] = {}
    for key in (_UPLOAD_VERSION, _REPLACE_VERSION, _TABLE_VERSION):
        _bump(key)
    st.rerun()


# --- Failed receipts (US-UPL-03, FR-10.2) ---------------------------------------------------


def _problems_section(
    store: SessionStore, services: Services, extraction: ExtractionResult
) -> None:
    failed = [e for e in extraction.per_image if e.status != "ok"]
    if extraction.per_image and not failed and not extraction.rows and not store.rows():
        st.info(NO_FOOD)
    for e in failed:
        label = _receipt_label(store, e.image_index)
        n = e.image_index + 1
        if e.status == "unreadable":
            st.warning(f"{label} couldn't be read. Please upload a clearer photo of it.")
        elif e.status == "not_a_receipt":
            st.warning(
                f"{label} doesn't look like a grocery receipt. Please upload a grocery receipt."
            )
        else:
            st.markdown(f"**{label}:**")
            if notices.model_error(e.error_kind, key=f"retry_receipt_{n}"):
                _read_again(
                    store, services, extraction, e.image_index, store.images()[e.image_index]
                )
        replacement = st.file_uploader(
            f"Replace receipt {n}",
            type=FILE_TYPES,
            key=f"replace_receipt_{n}_{_version(_REPLACE_VERSION)}",
        )
        if replacement is not None:
            result = prepare_image(replacement.getvalue())
            if result.status == "ok" and result.image is not None:
                store.replace_image(e.image_index, result.image)
                store.replace_image_name(e.image_index, replacement.name)
                _bump(_REPLACE_VERSION)
                _read_again(store, services, extraction, e.image_index, result.image)
            elif result.reason is not None:
                st.warning(f"`{_safe(replacement.name)}` {REJECTED[result.reason]}")


def _read_again(
    store: SessionStore,
    services: Services,
    extraction: ExtractionResult,
    index: int,
    image: PreparedImage,
) -> None:
    """Read one receipt again and add its items without losing edits (BR-D5)."""
    with notices.progress(f"Reading receipt {index + 1}"):
        new: ImageExtraction = services.extraction.extract_one(image, index)
    per_image = [new if e.image_index == index else e for e in extraction.per_image]
    rows = store.rows()
    if new.status == "ok":
        rows = services.extraction.merge_into(rows, new)
        store.set_confirmed_list(None)
    store.set_extraction(ExtractionResult(per_image=per_image, rows=rows))
    _set_rows(store, rows)
    st.rerun()


# --- 2. Review and 3. Confirm ----------------------------------------------------------------


def _review_section(store: SessionStore, extraction: ExtractionResult | None) -> None:
    st.subheader("2. Review your ingredients")
    rows = store.rows()
    if store.confirmed_list() is not None:  # BR-K5
        ingredient_table.render_read_only(rows)
        st.success(f"Ingredient list confirmed ({len(rows)} items).")
        if st.button("Edit list", key="edit_list_button"):
            store.set_confirmed_list(None)
            st.rerun()
        st.caption("Next: choose your recipe preferences.")
        return

    pending = pending_review_count(rows)
    if pending:  # BR-R9
        st.info("1 item needs review." if pending == 1 else f"{pending} items need review.")
    for row in [r for r in rows if r.needs_review]:  # BR-R2, U2-D16
        text, button = st.columns([5, 1])
        text.warning(
            f"{row.raw_text or '(no receipt text)'} - **{row.name}** - "
            f"{row.explanation or 'no explanation'}"
        )
        if button.button("Looks right", key=f"looks_right_{row.row_id}"):
            _set_rows(
                store,
                [
                    r.model_copy(update={"needs_review": False}) if r.row_id == row.row_id else r
                    for r in rows
                ],  # fmt: skip
            )
            st.rerun()

    for message in st.session_state.pop(_EDIT_MESSAGES, []):
        st.warning(EDIT_MESSAGES[message])
    edited = ingredient_table.render(rows, key=f"ingredient_table_{_version(_TABLE_VERSION)}")
    _apply(store, rows, edited)

    name_col, add_col = st.columns([4, 1])
    new_name = name_col.text_input(
        "Add an ingredient",
        key=f"add_ingredient_input_{_version(_TABLE_VERSION)}",
        max_chars=60,
        placeholder="for example rice or soy sauce",
        help=PANTRY_HINT,
    )
    if add_col.button("Add", key="add_ingredient_button"):
        _apply(store, rows, [*_as_table(rows), TableRow(name=new_name, ok=True)], force=True)
    st.caption(PANTRY_HINT + " You can also type in the last row of the table.")

    _duplicate_boxes(store, rows)
    _confirm_section(store, rows)


def _apply(
    store: SessionStore, rows: list[IngredientRow], edited: list[TableRow], force: bool = False
) -> None:
    outcome = apply_edits(rows, edited)
    if outcome.rows != rows or outcome.messages or force:
        st.session_state[_EDIT_MESSAGES] = outcome.messages
        _set_rows(store, outcome.rows)
        st.rerun()


def _duplicate_boxes(store: SessionStore, rows: list[IngredientRow]) -> None:
    groups: list[str] = []
    for r in rows:
        if r.duplicate_group is not None and r.duplicate_group not in groups:
            groups.append(r.duplicate_group)
    for group in groups:  # BR-R8
        members = [r for r in rows if r.duplicate_group == group]
        with st.container(border=True):
            listed = "; ".join(
                f"{m.name} ({ingredient_table.source_label(m)}"
                + (f", {m.on_receipt}" if m.on_receipt else "")
                + ")"
                for m in members
            )
            st.markdown(f"**Possible duplicate:** {listed}")
            merge, keep = st.columns(2)
            if merge.button("Merge", key=f"dup_merge_{group}"):
                _set_rows(store, resolve_duplicate(rows, group, "merge"))
                st.rerun()
            if keep.button("Keep both", key=f"dup_keep_{group}"):
                _set_rows(store, resolve_duplicate(rows, group, "keep_both"))
                st.rerun()


def _blocked_text(check: ConfirmCheck, rows: list[IngredientRow]) -> str:
    if check == "pending_review":
        n = pending_review_count(rows)
        return "1 item still needs review." if n == 1 else f"{n} items still need review."
    if check == "empty":
        return "Add at least one ingredient."
    return f"Remove items until the list has 60 or fewer (now {len(rows)})."


def _confirm_section(store: SessionStore, rows: list[IngredientRow]) -> None:
    st.subheader("3. Confirm")
    check = confirm_check(rows)
    clicked = st.button(
        "Confirm ingredient list",
        key="confirm_list_button",
        type="primary",
        disabled=check != "ok",
    )
    if check != "ok":  # BR-K2
        st.caption(_blocked_text(check, rows))
    if clicked:
        store.set_confirmed_list(to_confirmed(rows))
        st.rerun()


# --- 4. Recipe preferences and 5. Your plan (U3) ----------------------------------------------


def _progress_label(call: int, total: int) -> str:
    return FIRST_CALL if call == 1 else f"Checking and improving the plan (try {call} of {total})"


def _generate(store: SessionStore, services: Services, prefs: RecipePreferences) -> None:
    """Business logic model Section 1: build the request, run the pipeline, keep the result."""
    dietary = store.dietary() or DietaryPreferences(onboarding_state="none")
    request = PlanRequest(
        source="generator",
        confirmed=store.confirmed_list(),
        preferences=prefs,
        dietary=dietary,
    )
    with st.status(FIRST_CALL) as status:

        def on_progress(call: int, total: int) -> None:  # BR-G10
            status.update(label=_progress_label(call, total))

        result = services.pipeline.run(request, on_progress=on_progress)
        status.update(label="Finished", state="complete")
    _push(store, result)
    store.set_preferences_changed(False)
    st.rerun()


def _preferences_section(store: SessionStore, services: Services) -> None:
    st.subheader("4. Recipe preferences")
    dietary = store.dietary()
    chosen = preference_form.render(
        store.recipe_preferences(), free_text=bool(dietary and dietary.other_text)
    )
    if chosen is not None:
        store.set_recipe_preferences(chosen)
        _generate(store, services, chosen)
    current = store.current_result()
    prefs = store.recipe_preferences()
    if store.preferences_changed() and current is not None and current.plan is not None:  # BR-P6
        st.info(OLD_PLAN_NOTE)
        if prefs is not None and st.button("Create a new plan", key="regenerate_button"):
            _generate(store, services, prefs)


def _plan_section(store: SessionStore, services: Services) -> None:
    current = store.current_result()
    if current is None:
        return
    st.subheader("5. Your plan")
    if current.status == "unavailable":
        prefs = store.recipe_preferences()
        if notices.model_error(current.error_kind, key="plan_retry") and prefs is not None:
            _generate(store, services, prefs)
        return
    plan_view.render(current, store.dietary(), services.icons, store.explanations())


# --- 6. Follow-ups (U4) -------------------------------------------------------------------------

UPDATING = "Updating your plan..."
EXPLAINING = "Explaining the step..."
THINKING = "Thinking about your question..."
NOT_CHANGED = "I couldn't make that change safely, so your plan is unchanged."
UPDATED = "I updated your plan."


def _push(store: SessionStore, result: PipelineResult) -> None:
    """A new current plan: explanations and the last notice belong to the old one (U4-D15)."""
    store.push_result(result)
    store.clear_explanations()
    store.set_followup_notice(None)


def _context(store: SessionStore, result: PipelineResult) -> FollowUpContext | None:
    prefs = store.recipe_preferences()
    if result.plan is None or prefs is None:
        return None
    return FollowUpContext(
        plan=result.plan,
        confirmed=store.confirmed_list(),
        preferences=prefs,
        dietary=store.dietary() or DietaryPreferences(onboarding_state="none"),
        conversation=store.conversation()[-CHAT_TURNS_SENT:],
        source="generator",
    )


def _say(store: SessionStore, text: str) -> None:
    store.append_turn(ChatTurn(role="assistant", text=text))


def _run_followup(
    store: SessionStore,
    services: Services,
    context: FollowUpContext,
    request: FollowUpAction | str,
) -> None:
    """Business logic model Section 3 (BR-R1, BR-R2, BR-R4)."""
    store.set_pending_followup(request)
    store.set_followup_notice(None)
    is_chat = isinstance(request, str)
    label = THINKING if is_chat else UPDATING
    if isinstance(request, FollowUpAction) and request.kind == "explain_step":
        label = EXPLAINING
    if isinstance(request, str):
        store.append_turn(ChatTurn(role="user", text=request))
    with st.status(label) as status:

        def on_progress(call: int, total: int) -> None:
            status.update(label=_progress_label(call, total))

        if isinstance(request, str):
            result = services.followup.handle_chat(request, context, on_progress=on_progress)
        else:
            result = services.followup.handle_action(request, context, on_progress=on_progress)
        status.update(label="Finished", state="complete")
    _apply_followup(store, context, request, result)
    st.rerun()


def _apply_followup(
    store: SessionStore,
    context: FollowUpContext,
    request: FollowUpAction | str,
    result: FollowUpResult,
) -> None:
    is_chat = isinstance(request, str)
    failed = result.kind == "unavailable" or (
        result.pipeline is not None and result.pipeline.status == "unavailable"
    )
    if not failed:  # keep the request for "Try again" (BR-R4)
        store.set_pending_followup(None)
    if result.kind == "plan_updated" and result.pipeline is not None:
        if result.pipeline.plan is not None:  # BR-R1
            _push(store, result.pipeline)
            if isinstance(request, FollowUpAction):
                store.set_recipe_preferences(new_preferences(request, context.preferences))
            if is_chat:
                _say(store, result.text or UPDATED)
        else:  # Q2 A: keep the current plan
            store.set_followup_notice(result)
            if is_chat:
                _say(store, NOT_CHANGED)
        return
    if result.kind == "explanation" and isinstance(request, FollowUpAction):  # BR-R2
        dish, step = request.dish_index or 0, request.step_index or 0
        store.add_explanation(plan_view.explanation_key(dish, step), result.text or "")
        _say(store, f"Dish {dish + 1} - Step {step + 1}: {result.text}")
        return
    if is_chat and result.kind in {"answer", "declined"}:
        _say(store, result.text or "")
        return
    store.set_followup_notice(result)


def _notice(store: SessionStore, services: Services, context: FollowUpContext) -> None:
    notice = store.followup_notice()
    if notice is None:
        return
    if notice.kind == "additional_list":  # BR-A7
        lines = []
        for d in notice.additional:
            parts = []
            if d.to_buy:
                parts.append("You'll also need: " + ", ".join(i.name for i in d.to_buy))
            if d.pantry:
                parts.append(
                    "Assumed pantry items (please check): " + ", ".join(i.name for i in d.pantry)
                )
            text = "; ".join(parts) or "Nothing extra"
            lines.append(
                f"- **Dish {d.dish_index + 1}. {plan_view.md(d.dish_name)}** - {plan_view.md(text)}"
            )
        st.markdown("**What else you need**\n\n" + "\n".join(lines))
        return
    if notice.kind == "declined":
        st.info(notice.text or "")
        return
    if notice.kind == "plan_updated" and notice.pipeline is not None:
        if notice.pipeline.status != "unavailable":  # no safe plan: plan kept (Q2 A)
            plan_view.render(notice.pipeline, store.dietary())
            st.caption("Your current plan above is unchanged.")
            return
        kind = notice.pipeline.error_kind
    else:
        kind = notice.error_kind
    pending = store.pending_followup()
    if notices.model_error(kind, key="fup_retry") and pending is not None:  # BR-R4
        _run_followup(store, services, context, pending)


def _followup_section(store: SessionStore, services: Services) -> None:
    current = store.current_result()
    if current is None:
        return
    context = _context(store, current)
    if context is None:  # BR-U1
        return
    st.subheader("6. Change or ask about your plan")
    _notice(store, services, context)
    previous = store.previous_result()
    can_go_back = previous is not None and previous.plan is not None
    request = followup_panel.render(
        context.plan, context.preferences, store.conversation(), can_go_back
    )
    if isinstance(request, followup_panel.GoBack) and previous is not None:  # BR-A5
        _push(store, previous)
        st.rerun()
    elif isinstance(request, followup_panel.ChatText):
        _run_followup(store, services, context, request.text)
    elif isinstance(request, FollowUpAction):
        _run_followup(store, services, context, request)
