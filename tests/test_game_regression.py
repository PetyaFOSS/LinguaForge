"""Regresión de extracción con el motor propio."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from linguaforge.cli import main
from linguaforge.core.project import Project

GAME = os.environ.get("LINGUAFORGE_TEST_GAME", "").strip()
GAME_PATH = Path(GAME) if GAME else None


@pytest.mark.skipif(
    GAME_PATH is None or not GAME_PATH.is_dir(),
    reason="juego de prueba no disponible",
)
def test_game_engine_extracts_dialogue_and_strings(tmp_path: Path) -> None:
    project = Project.create(tmp_path / "regresion", GAME_PATH)
    project.close()
    code = main(
        ["extract", "--project", str(project.path), "--game-engine"]
    )
    assert code == 0
    data = json.loads(project.units_path.read_text(encoding="utf-8"))
    units = data["units"]
    kinds = {}
    for unit in units:
        kinds[unit.get("kind")] = kinds.get(unit.get("kind"), 0) + 1
    assert len(units) >= 10_000
    assert kinds.get("dialogue", 0) >= 10_000
    assert kinds.get("string", 0) >= 100
