"""Regresión de extracción de DDLC con el motor propio."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from linguaforge.cli import main
from linguaforge.core.project import Project

DDLC = Path("/home/catp/Escritorio/prueva 3/DDLC-1.1.1-pc")


@pytest.mark.skipif(not DDLC.is_dir(), reason="DDLC de prueba no disponible")
def test_ddlc_game_engine_extracts_dialogue_and_strings(tmp_path: Path) -> None:
    project = Project.create(tmp_path / "ddlc_regresion", DDLC)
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
