"""Layer rules (NR-1, component-dependency.md): checked by reading imports with ast."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "receiptchef"


def _modules() -> list[Path]:
    return list(SRC.rglob("*.py"))  # prototype kitchen.py removed in U3 (U3-D16)


def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def _layer(path: Path) -> str:
    rel = path.relative_to(SRC)
    return rel.parts[0] if len(rel.parts) > 1 else rel.stem


@pytest.mark.parametrize("path", _modules(), ids=lambda p: str(p.relative_to(SRC)))
def test_layer_rules(path: Path) -> None:
    imports = _imports(path)
    layer = _layer(path)
    if any(name == "anthropic" or name.startswith("anthropic.") for name in imports):
        assert path == SRC / "infra" / "llm_client.py", (
            "only infra/llm_client.py may import anthropic"
        )
    if any(name == "streamlit" or name.startswith("streamlit.") for name in imports):
        assert layer in {"ui", "app"}, "only ui/ and app.py may import streamlit"
    project = {
        n.split(".")[1] for n in imports if n.startswith("receiptchef.") and n.count(".") >= 1
    }
    allowed = {
        "domain": {"domain"},
        "infra": {"domain", "infra"},
        "services": {"domain", "infra", "services"},
        "ui": {"domain", "infra", "services", "ui"},
        "app": {"domain", "infra", "services", "ui"},
        "__init__": set(),
    }[layer]
    assert project <= allowed, f"{layer} imports {project - allowed}"


def test_no_forbidden_calls() -> None:
    """NFR-1.6: no eval / exec / pickle in application code."""
    for path in _modules():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id not in {"eval", "exec"}, path
        assert "pickle" not in _imports(path), path
