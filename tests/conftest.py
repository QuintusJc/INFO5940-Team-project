"""Shared test setup (NFR Design P-8): environment isolation, network guard, Hypothesis profiles."""

from __future__ import annotations

import os
import socket
from collections.abc import Iterator
from pathlib import Path

import pytest
from hypothesis import HealthCheck, settings

# PBT-08: shrinking stays on (Hypothesis default). The "ci" profile is derandomized so every run
# uses the same examples, and print_blob prints a @reproduce_failure line for any failure.
settings.register_profile(
    "ci",
    derandomize=True,
    print_blob=True,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.register_profile("dev", print_blob=True, deadline=None)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "ci"))


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Never read the real key or touch the real preferences file."""
    monkeypatch.setenv("RECEIPTCHEF_PREFERENCES_PATH", str(tmp_path / "prefs" / "preferences.json"))
    monkeypatch.setenv("RECEIPTCHEF_DOTENV_PATH", str(tmp_path / "no.env"))
    for name in (
        "ANTHROPIC_API_KEY",
        "RECEIPTCHEF_MODEL",
        "RECEIPTCHEF_EFFORT",
        "RECEIPTCHEF_LOG_LEVEL",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(autouse=True)
def _no_network(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """NR-10: unit tests may not open network connections (tests marked `live` may)."""
    if request.node.get_closest_marker("live") is None:

        def guard(*_args: object, **_kwargs: object) -> None:
            raise RuntimeError("network access is not allowed in unit tests")

        monkeypatch.setattr(socket.socket, "connect", guard)
        monkeypatch.setattr(socket, "create_connection", guard)
    yield
