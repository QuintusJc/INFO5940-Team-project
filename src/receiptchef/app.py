"""ReceiptChef app shell (C-01). Run: uv run streamlit run src/receiptchef/app.py"""

from __future__ import annotations

import streamlit as st

from receiptchef.infra.config import Effort, Settings, load_settings
from receiptchef.infra.data_loader import (
    DataFileError,
    load_dietary_terms,
    load_icon_catalog,
    load_reference_recipes,
    load_sample_responses,
)
from receiptchef.infra.llm_client import AnthropicLLMClient
from receiptchef.infra.logging_setup import configure_logging
from receiptchef.infra.preferences_store import PreferencesStore
from receiptchef.infra.sample_llm_client import SampleLLMClient
from receiptchef.services.registry import Services, make_services
from receiptchef.ui import navigation
from receiptchef.ui.pages import generator, onboarding, planner, settings
from receiptchef.ui.session import SessionStore
from receiptchef.ui.session_reset import set_sample_mode
from receiptchef.ui.widgets import notices
from receiptchef.ui.widgets.banner import render_banner

SETUP_STEPS = """
1. Copy `.env.example` to `.env` in the project folder.
2. Put your key after `ANTHROPIC_API_KEY=`.
3. Restart the app with `uv run streamlit run src/receiptchef/app.py`.
"""


SAMPLE_OFFER = (
    "No key yet? You can **try sample mode**: a saved example receipt and plan, with no AI calls."
)


@st.cache_resource(show_spinner=False)
def _cached_services(api_key: str, model: str, effort: Effort) -> Services:
    """Data files are loaded once per process together with the services (PU3-5, U3-D22)."""
    return make_services(
        AnthropicLLMClient(api_key=api_key, model=model, effort=effort),
        load_reference_recipes(),
        load_dietary_terms(),
        load_icon_catalog(),
    )


@st.cache_resource(show_spinner=False)
def _cached_sample_services() -> Services:
    """(Could) Normal services on recorded responses; cached apart from the real ones (S-D7)."""
    return make_services(
        SampleLLMClient(load_sample_responses()),
        load_reference_recipes(),
        load_dietary_terms(),
        load_icon_catalog(),
    )


def build_services(config: Settings, sample: bool = False) -> Services:
    """Create the services once per process and model (U1-D13); sample mode never builds the
    Anthropic client (FR-10.5, NR-S-1)."""
    if sample:
        return _cached_sample_services()
    if config.api_key is None:
        raise RuntimeError("build_services needs an API key")
    return _cached_services(config.api_key.get_secret_value(), config.model, config.effort)


def show_data_error(error: DataFileError) -> None:
    st.error(
        f"ReceiptChef could not load its data file `{error.path.name}` ({error.reason}). "
        "Get a fresh copy of the project's data folder, then restart the app."
    )


def show_setup_message(store: SessionStore) -> None:
    st.error("ReceiptChef needs an Anthropic API key")
    st.markdown(SETUP_STEPS)
    st.markdown(SAMPLE_OFFER)  # BR-S1
    if st.button("Try sample mode", key="try_sample_mode"):
        set_sample_mode(store, True)
        st.rerun()


def main() -> None:
    st.set_page_config(page_title="ReceiptChef", page_icon="🍚")
    configure_logging()
    config = load_settings()
    render_banner()
    store = SessionStore()
    sample = store.sample_mode()
    if config.api_key is None and not sample:  # BR-S1: no client, no model call
        show_setup_message(store)
        return
    if sample:  # BR-S14
        notices.sample_banner()

    prefs_store = PreferencesStore(config.preferences_path)
    loaded = prefs_store.load()
    if loaded.status == "ok":
        store.set_dietary(loaded.preferences)
    else:
        store.set_dietary(None)

    if loaded.status != "ok":  # BR-S2
        corrupt = loaded.status == "corrupt"
        pages = [
            st.Page(
                lambda: onboarding.render(store, prefs_store, corrupt=corrupt),
                title="Welcome",
                url_path="welcome",
                default=True,
            )
        ]
    else:  # BR-S3
        try:
            services = build_services(config, sample)
        except DataFileError as error:  # U3-D22
            show_data_error(error)
            return
        generator_page = st.Page(
            lambda: generator.render(store, services),
            title="Generator",
            url_path="generator",
            default=True,
        )
        planner_page = st.Page(
            lambda: planner.render(store, services), title="Planner", url_path="planner"
        )
        pages = [
            generator_page,
            planner_page,
            st.Page(
                lambda: settings.render(store, prefs_store), title="Settings", url_path="settings"
            ),
        ]
        navigation.register({"generator": generator_page, "planner": planner_page})  # U5-D3
    st.navigation(pages).run()


main()
