"""App banner (U1-D16), adapted from the prototype `kitchen_banner` (D-15)."""

from __future__ import annotations

import base64
from functools import cache
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parents[2] / "assets"
TAGLINE = "Turn your grocery receipts into recipes that fit your diet."


@cache
def banner_html() -> str:
    font = base64.b64encode((ASSETS / "wordmark.woff2").read_bytes()).decode()
    art = base64.b64encode((ASSETS / "kitchen-art.webp").read_bytes()).decode()
    css = (ASSETS / "kitchen.css").read_text(encoding="utf-8")
    return f"""
    <style>
    @font-face {{font-family:KitchenDisplay;font-weight:100 900;
      src:url(data:font/woff2;base64,{font});}}
    {css}
    </style>
    <section class="rc-hero">
      <div class="intro"><h1>ReceiptChef</h1><p>{TAGLINE}</p></div>
      <img alt="" src="data:image/webp;base64,{art}">
    </section>
    """


def render_banner() -> None:
    st.html(banner_html())
