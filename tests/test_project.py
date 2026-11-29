"""Project: creación, rutas, units.json atómico y TM única."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from linguaforge.core.errors import UnitsFileError
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.project import Project


def test_create_and_load(tmp_path: Path, sample_game: Path) -> None:
    project = Project.create(tmp_path / "proj", sample_game, src="en", tgt="es")
    try:
        assert project.config_path.is_file()
        assert project.units_path.is_file()
        assert project.tm_path.is_file()
        assert project.glossary_path.is_file()
        assert project.workspace.is_dir()
        assert len(project.load_glossary()) == 6
        assert project.load_units() == []
        assert project.config.project.game_path == str(sample_game)
        assert project.tm is project.tm
        assert project.tm.default_max_candidates == 2000
    finally:
        project.close()

    loaded = Project.load(tmp_path / "proj")
    assert loaded.config.project.name == "proj"
    loaded.close()


def test_units_roundtrip_and_engine(tmp_path: Path, sample_game: Path) -> None:
    project = Project.create(tmp_path / "proj", sample_game)
    try:
        units = [
            TranslationUnit(
                id="u1",
                source="Hello",
                mt_source="Hello from English",
                target="Hola",
                status=UnitStatus.REVIEWED,
                provider="fake",
                kind="dialogue",
                speaker="e",
                context_prev="Before",
                context_next="After",
                origin="game/script.rpy:1",
                notes="nota",
                confidence=1.0,
            )
        ]
        project.save_units(units, engine="fake_engine")
        loaded = project.load_units()
        assert loaded == units
        assert project.engine_id == "fake_engine"
        data = json.loads(project.units_path.read_text(encoding="utf-8"))
        assert data["schema"] == 1
        assert data["units"][0]["status"] == "reviewed"
    finally:
        project.close()


def test_units_schema_must_be_one(tmp_path: Path, sample_game: Path) -> None:
    project = Project.create(tmp_path / "proj", sample_game)
    try:
        project.units_path.write_text(
            json.dumps({"schema": 2, "units": []}),
            encoding="utf-8",
        )
        with pytest.raises(UnitsFileError, match="schema 1"):
            project.load_units()
    finally:
        project.close()
