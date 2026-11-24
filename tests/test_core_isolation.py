"""El núcleo no debe acoplarse a ningún motor ni a los plugins."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

CORE_DIR = Path(__file__).resolve().parents[1] / "src" / "linguaforge" / "core"
CORE_FILES = sorted(CORE_DIR.glob("*.py"))


def test_core_files_are_present() -> None:
    assert CORE_FILES


@pytest.mark.parametrize("path", CORE_FILES, ids=lambda path: path.name)
def test_core_file_is_isolated(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert "renpy" not in text.casefold(), f"{path.name} menciona el motor concreto"
    assert "linguaforge.plugins" not in text, f"{path.name} referencia plugins"

    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith("linguaforge.plugins"), path.name
        elif isinstance(node, ast.ImportFrom):
            assert not (node.module or "").startswith("linguaforge.plugins"), path.name
            if node.module == "linguaforge":
                for alias in node.names:
                    assert alias.name != "plugins", path.name
