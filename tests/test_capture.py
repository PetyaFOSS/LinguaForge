"""Captura de textos y cosecha (harvest)."""

from __future__ import annotations

import json
from pathlib import Path

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.project import Project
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
    assert report["filtered"]["vacía/solo etiquetas"] == 3
    assert report["filtered"]["número/fecha/contador"] == 1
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


def test_harvest_filters_noise_categories(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    game.mkdir()
    _merged, report = harvest_units(
        game,
        [],
        [
            "Image 'bg room' not found.",
            "{#file_time}2026-11-28",
            "12/20",
            '"Hola, ¿qué tal?"',
            "Texto en español con acentos: áéí",
            "▸▸▸",
            "aB#@!1-",
            "A normal UI string",
        ],
    )
    filtered = report["filtered"]
    assert filtered["mensaje de imagen"] == 1
    assert filtered["fecha formateada"] == 1
    assert filtered["número/fecha/contador"] == 1
    assert filtered["probablemente español"] == 2
    assert filtered["glitch/símbolos"] >= 1
    assert report["new"] == 1


def test_harvest_include_uncertain(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    game.mkdir()
    _merged, normal = harvest_units(
        game, [], ["Hola, ¿qué tal?", "▸▸▸"]
    )
    _merged, forced = harvest_units(
        game, [], ["Hola, ¿qué tal?", "▸▸▸"], include_uncertain=True
    )
    assert normal["new"] == 0
    assert forced["new"] == 1


def test_fix_tagged_date_preserves_month_and_weekday() -> None:
    from linguaforge.plugins.renpy.capture import fix_tagged_date

    assert fix_tagged_date(
        "{#month}November", "{#month}"
    ) == "{#month}noviembre"
    assert fix_tagged_date(
        "{#weekday}Wednesday", "{#weekday}"
    ) == "{#weekday}miércoles"
    assert (
        fix_tagged_date("{#month}January", "{#month}enero")
        == "{#month}enero"
    )
    assert fix_tagged_date("sin etiqueta", "sin etiqueta") == "sin etiqueta"


def test_find_capture_searches_copy_and_reports_tried(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.capture import find_capture

    game = tmp_path / "Juego-1.0-pc"
    (game / "game").mkdir(parents=True)
    found, tried = find_capture(game)
    assert found is None
    assert tried

    copy = tmp_path / "Juego-1_0-pc_linguaforge_es"
    (copy / "game").mkdir(parents=True)
    capture = copy / "game" / "zz_linguaforge_capture.json"
    capture.write_text('{"schema":1,"strings":[]}', encoding="utf-8")
    found, tried = find_capture(game)
    assert found == capture
    assert capture in tried


def test_harvest_cli_dry_run_does_not_write(tmp_path: Path, sample_game: Path, capsys) -> None:
    from linguaforge.cli import main

    project = Project.create(tmp_path / "proj_capture_dry", sample_game)
    capture = tmp_path / "capture.json"
    capture.write_text(
        '{"schema":1,"strings":["Nueva cadena"]}', encoding="utf-8"
    )
    before = (project.path / "units.json").read_text(encoding="utf-8")
    code = main(
        [
            "harvest",
            str(project.path),
            "--from",
            str(capture),
            "--dry-run",
            "--offline",
        ]
    )
    after = (project.path / "units.json").read_text(encoding="utf-8")
    output = capsys.readouterr().out
    project.close()
    assert code == 0
    assert "dry-run: no se escribió nada" in output
    assert before == after


def test_capture_script_merges_previous_session() -> None:
    text = capture_script()
    assert "_lf_capture_load" in text
    assert "json.load" in text
    assert "_lf_capture_strings.add" in text
    assert "zz_linguaforge_capture.json" in text
