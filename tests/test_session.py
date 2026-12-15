"""SessionStore over a plain dict (C-07, U1-D10)."""

from __future__ import annotations

from typing import Any

from receiptchef.domain.models import ChatTurn, DietaryPreferences, PreparedImage
from receiptchef.domain.results import PipelineResult
from receiptchef.ui.session import SessionStore


def test_defaults_are_empty() -> None:
    store = SessionStore({})
    assert store.dietary() is None
    assert store.images() == [] and store.rows() == [] and store.conversation() == []
    assert store.current_result() is None and store.previous_result() is None
    assert store.preferences_changed() is False


def test_round_trips_values() -> None:
    state: dict[str, Any] = {}
    store = SessionStore(state)
    prefs = DietaryPreferences(onboarding_state="none")
    store.set_dietary(prefs)
    store.set_preferences_changed(True)
    assert SessionStore(state).dietary() == prefs  # survives a new store on the same state
    assert SessionStore(state).preferences_changed() is True


def test_result_history() -> None:
    store = SessionStore({})
    first = PipelineResult(status="unavailable", error_kind="timeout")
    second = PipelineResult(status="insufficient_ingredients")
    store.push_result(first)
    assert store.current_result() == first and store.previous_result() is None
    store.push_result(second)
    assert store.current_result() == second and store.previous_result() == first


def test_images_and_conversation_are_copies() -> None:
    store = SessionStore({})
    a = PreparedImage(data=b"a", media_type="image/jpeg")
    b = PreparedImage(data=b"b", media_type="image/jpeg")
    store.set_images([a])
    store.images().append(b)  # mutating a returned list does not change the store
    assert store.images() == [a]
    store.replace_image(0, b)
    assert store.images() == [b]
    store.append_turn(ChatTurn(role="user", text="hi"))
    assert [t.text for t in store.conversation()] == ["hi"]


def test_image_names_follow_images() -> None:
    """[U2] U2-D1: names kept in the same order as images."""
    store = SessionStore({})
    assert store.image_names() == []
    store.set_image_names(["a.jpg", "b.png"])
    store.image_names().append("c.webp")
    assert store.image_names() == ["a.jpg", "b.png"]
    store.replace_image_name(1, "b2.png")
    assert store.image_names() == ["a.jpg", "b2.png"]
