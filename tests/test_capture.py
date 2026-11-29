"""Captura de textos y cosecha (harvest)."""

from __future__ import annotations

import json
from pathlib import Path

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.plugins.renpy.capture import (
    CAPTURE_SCRIPT,
    capture_script,
    harvest_units,
    load_capture,
)


def test_capture_script_is_safe_and_compatible() -> None:
    text = capture_script()
    assert "init 999 python" in text
    assert "translate_string" in text
    assert "periodic_callbacks" in text
    assert "zz_linguaforge_capture.json" in text
    assert "ensure_ascii=False" in text
    assert "f\"" not in text
    assert CAPTURE_SCRIPT == "zz_linguaforge_capture.rpy"


def test_load_capture_validates_schema(tmp_path: Path) -> None:
    path = tmp_path / "capture.json"
    path.write_text(
        json.dumps({"schema": 1, "strings": ["A", "", 3, "B"]}),
        encoding="utf-8",
    )
    assert load_capture(path) == ["A", "", "B"]
    path.write_text(json.dumps({"schema": 2, "strings": []}), encoding="utf-8")
    try:
        load_capture(path)
    except ValueError as exc:
        assert "esquema" in str(exc)
    else:
        raise AssertionError("se esperaba ValueError")


def test_harvest_filters_and_keeps_markers(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    tl = game / "game" / "tl" / "spanish"
    tl.mkdir(parents=True)
    (tl / "script.rpy").write_text(
        'translate spanish strings:\n\n'
        '    old "Ya en tl"\n'
        '    new "Ya traducida"\n',
        encoding="utf-8",
    )
    units = [
        TranslationUnit(
            id="u1",
            source="Ya extraída",
            target="Traducida",
            kind="string",
            status=UnitStatus.MT,
        )
    ]
    merged, report = harvest_units(
        game,
        units,
        [
            "",
            "   ",
            "12345",
            "{b}{/b}",
            "Ya extraída",
            "Traducida",
            "Ya en tl",
            "Ya traducida",
            "Hola [nombre]",
            "Hola [nombre]",
            "Texto {b}visible{/b}",
        ],
    )
    assert report["read"] == 11
    assert report["new"] == 2
    assert {unit.source for unit in merged} >= {
        "Hola [nombre]",
        "Texto {b}visible{/b}",
    }
    assert report["filtered"]["vacía"] == 2
    assert report["filtered"]["solo números/puntuación"] == 1
    assert report["filtered"]["solo etiquetas"] == 1
    assert report["filtered"]["ya extraída"] == 2
    assert report["filtered"]["ya traducida"] == 2
    assert report["filtered"]["duplicada"] == 1


def test_harvest_is_idempotent(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    game.mkdir()
    merged, report = harvest_units(
        game,
        [],
        ["Nueva cadena", "Nueva cadena", "[var] {tag} texto"],
    )
    assert report["new"] == 2
    again, second = harvest_units(game, merged, ["Nueva cadena", "[var] {tag} texto"])
    assert second["new"] == 0
    assert len(again) == len(merged)
