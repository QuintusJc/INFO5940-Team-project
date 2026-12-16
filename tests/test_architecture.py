"""Layer rules (NR-1, component-dependency.md): checked by reading imports with ast."""

from __future__ import annotations

import ast
import builtins
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src" / "receiptchef"
TESTS = Path(__file__).resolve().parent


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


# Change request 2026-12-16 (Python 3.12+, NFR-1.1): AppTest.from_function runs only the
# function's own source as a new script, so the test module's imports do not apply inside it.
# Before Python 3.14, parameter annotations, defaults and the return annotation are evaluated
# when the function is defined, so they may use built-in names only (e.g. `fake: object`).
_BUILTIN_NAMES = frozenset(dir(builtins))


def _apptest_signature_problems(source: str) -> tuple[set[str], list[str]]:
    """Return (functions passed to AppTest.from_function, signature problems)."""
    tree = ast.parse(source)
    targets = {
        node.args[0].id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "from_function"
        and node.args
        and isinstance(node.args[0], ast.Name)
    }
    problems: list[str] = []
    found: set[str] = set()
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) or node.name not in targets:
            continue
        found.add(node.name)
        args = node.args
        params = [*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg]
        exprs: list[ast.expr] = [p.annotation for p in params if p and p.annotation]
        exprs += [d for d in (*args.defaults, *args.kw_defaults) if d is not None]
        if node.returns is not None:
            exprs.append(node.returns)
        problems += [
            f"{node.name}: '{sub.id}' is not a built-in name"
            for expr in exprs
            for sub in ast.walk(expr)
            if isinstance(sub, ast.Name) and sub.id not in _BUILTIN_NAMES
        ]
    problems += [f"{name}: not a module-level function" for name in sorted(targets - found)]
    return targets, problems


def _apptest_files() -> list[Path]:
    return [
        path
        for path in sorted(TESTS.glob("test_*.py"))
        if _apptest_signature_problems(path.read_text(encoding="utf-8"))[0]
    ]


@pytest.mark.parametrize("path", _apptest_files(), ids=lambda p: p.name)
def test_apptest_page_functions_use_builtin_names_only(path: Path) -> None:
    _, problems = _apptest_signature_problems(path.read_text(encoding="utf-8"))
    assert not problems, f"{path.name}: {problems} (AppTest runs the function alone; see "
    "technical-environment.md, Testing)"


def test_apptest_guard_finds_the_page_files() -> None:
    assert len(_apptest_files()) >= 6


def test_apptest_guard_catches_non_builtin_names() -> None:
    bad = (
        "from typing import Any\n"
        "def _page(fake: Any, n: int = LIMIT) -> typing.Any:\n    pass\n"
        "AppTest.from_function(_page)\n"
    )
    good = "def _page(fake: object, icons: bool = False) -> None:\n    pass\n"
    good += "AppTest.from_function(_page)\n"
    assert len(_apptest_signature_problems(bad)[1]) == 3
    assert _apptest_signature_problems(good)[1] == []
