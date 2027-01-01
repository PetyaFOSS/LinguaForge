"""Regresiones de la revisión: compatibilidad, raíces game/ y casos límite."""

from __future__ import annotations

import ast
import io
import shutil
import zlib
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import pytest

from linguaforge.cli import main
from linguaforge.core.errors import InjectionError, LinguaForgeError
from linguaforge.core.glossary import Glossary
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.project import Project
from linguaforge.core.translation_memory import TMEntry, TranslationMemory
from linguaforge.plugins.renpy import capture, game_report, image_translation, sdk
from linguaforge.plugins.renpy.injector import inject
from linguaforge.plugins.renpy.rpa_extractor import (
    read_entry,
    read_header,
    read_index,
    write_archive,
)
from linguaforge.plugins.renpy.tl_parser import (
    parse,
    quote_renpy_literal,
    serialize,
)
from linguaforge.providers.tm_provider import TMProvider

GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden" / "tl_spanish"


def test_translation_unit_conserva_orden_posicional_de_la_especificacion() -> None:
    unit = TranslationUnit("u1", "Hello", "Hola", UnitStatus.MT)
    assert unit.target == "Hola"
    assert unit.status is UnitStatus.MT
    assert unit.mt_source is None


def test_injection_error_es_codigo_6() -> None:
    assert InjectionError.exit_code == 6


def test_parser_bom_nota_y_sentencia_intermedia_con_cadena() -> None:
    text = (
        "\ufefftranslate spanish start:\n"
        "\n"
        '    # NOTE: this is a "translator note"\n'
        '    # e "Hello"\n'
        '    $ flag = "not dialogue"\n'
        '    voice "voice.ogg"\n'
        '    e "Hola"\n'
    )
    parsed = parse(text)
    assert [(entry.unit_id, entry.source) for entry in parsed.entries] == [
        ("start#0", "Hello")
    ]
    assert parsed.warnings == []
    assert serialize(parsed) == text


def test_literal_escapa_controles_c1_y_separadores() -> None:
    value = "a\x85b\u2028c\n\"\\"
    literal = quote_renpy_literal(value, "u1")
    assert "\n" not in literal
    assert ast.literal_eval(literal) == value


def test_detecta_version_del_motor_si_se_pasa_game_dir(tmp_path: Path) -> None:
    root = tmp_path / "juego"
    game = root / "game"
    game.mkdir(parents=True)
    (root / "renpy").mkdir()
    (root / "renpy" / "__init__.py").write_text(
        "version_tuple = (8, 5, 3, 1)\n", encoding="utf-8"
    )
    assert sdk.detect_game_engine_version(game) == (8, 5, 3)


def test_inyecta_si_se_pasa_game_dir_como_raiz(tmp_path: Path) -> None:
    workspace = tmp_path / "work"
    shutil.copytree(GOLDEN, workspace / "tl_generated" / "spanish")
    game = tmp_path / "juego" / "game"
    game.mkdir(parents=True)
    unit = TranslationUnit(
        id="start#0",
        source="Hello",
        target="Hola",
        status=UnitStatus.MT,
        kind="dialogue",
    )
    report = inject(game, [unit], workspace, {"overwrite": True})
    assert (tmp_path / "juego" / "game" / "tl" / "spanish").is_dir()
    assert not (game / "game").exists()
    assert report.written_files


def test_inject_dry_run_no_escribe_en_workspace_ni_mueve_respaldos(tmp_path: Path) -> None:
    workspace = tmp_path / "work"
    shutil.copytree(GOLDEN, workspace / "tl_generated" / "spanish")
    game = tmp_path / "juego"
    game_dir = game / "game"
    game_dir.mkdir(parents=True)
    legacy = game_dir / "tl" / "spanish.bak-20260101-010203"
    legacy.mkdir(parents=True)
    (legacy / "old.txt").write_text("viejo", encoding="utf-8")
    unit = TranslationUnit(
        id="start#0",
        source="Hello",
        target="Hola",
        status=UnitStatus.MT,
        kind="dialogue",
    )
    report = inject(game, [unit], workspace, {"dry_run": True})
    assert report.written_files
    assert legacy.is_dir()
    assert not (workspace / "tl_out").exists()
    assert not (game_dir / "tl" / "spanish").exists()


def test_doctor_game_acepta_game_dir_como_raiz(tmp_path: Path) -> None:
    root = tmp_path / "juego"
    game = root / "game"
    (game / "sub").mkdir(parents=True)
    (game / "script.rpy").write_text('label start:\n    "Hola"\n', encoding="utf-8")
    (game / "sub" / "extra.rpy").write_text('label x:\n    "Hola"\n', encoding="utf-8")
    write_archive(game / "sub" / "archive.rpa", {"x.rpy": b"label x: pass"})
    report = game_report.build_report(game)
    assert report["loose_scripts"]["rpy"] == 2
    assert any(item["path"] == "sub/archive.rpa" for item in report["archives"])


def test_informe_imagenes_no_falla_con_rutas_de_archivo_relativas(tmp_path: Path) -> None:
    entry = image_translation.ImageEntry(
        path="game/images/start.png",
        width=10,
        height=10,
        sha256="x",
        archive="game/archive.rpa",
    )
    payload = image_translation.report_payload([entry], tmp_path.resolve())
    assert payload["images"][0]["path"] == "game/images/start.png"


def test_captura_convierte_fechas_cortas() -> None:
    assert capture.fix_tagged_date(
        "{#month_short}Jan", "{#month_short}"
    ) == "{#month_short}ene"
    assert capture.fix_tagged_date(
        "{#weekday_short}Mon", "{#weekday_short}"
    ) == "{#weekday_short}lun"


def test_tm_usa_mt_source_como_clave(tmp_path: Path) -> None:
    memory = TranslationMemory(tmp_path / "tm.sqlite")
    try:
        provider = TMProvider({}, tm=memory)
        unit = TranslationUnit(
            id="u1",
            source="Привет",
            mt_source="Hello",
            target="Hola",
            status=UnitStatus.MT,
        )
        assert provider.record([unit], "en", "es") == 1
        entry = memory.lookup_exact("Hello")
        assert entry is not None and entry.target == "Hola"
        result = provider.translate_batch(
            [TranslationUnit(id="u2", source="Привет", mt_source="Hello")],
            "en",
            "es",
        )
        assert result and result[0].text == "Hola"
    finally:
        memory.close()


def test_rpa1_escritor_genera_formato_real_y_roundtrip(tmp_path: Path) -> None:
    archive = tmp_path / "uno.rpi"
    write_archive(
        archive,
        {"a.txt": b"hola", "b.txt": b"mundo"},
        version="RPA-1.0",
    )
    assert archive.read_bytes()[:2] == b"\x78\x9c"
    assert read_header(archive).version == "RPA-1.0"
    index = read_index(archive)
    assert read_entry(archive, index["a.txt"]) == b"hola"
    assert read_entry(archive, index["b.txt"]) == b"mundo"


def test_cli_capture_sobre_original_se_rechaza(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    game_dir = game / "game"
    game_dir.mkdir(parents=True)
    (game_dir / "script.rpy").write_text("label start:\n    return\n", encoding="utf-8")
    project = Project.create(tmp_path / "proj", game)
    shutil.copytree(GOLDEN, project.workspace / "tl_generated" / "spanish")
    project.save_units(
        [
            TranslationUnit(
                id="start#0",
                source="Hello",
                target="Hola",
                status=UnitStatus.MT,
            )
        ],
        engine="renpy",
    )
    project.close()
    err = io.StringIO()
    with redirect_stderr(err), redirect_stdout(io.StringIO()):
        code = main(["inject", "--project", str(tmp_path / "proj"), "--capture"])
    assert code == 2
    assert "--capture" in err.getvalue()
    assert not (game_dir / "zz_linguaforge_capture.rpy").exists()


def test_cli_extract_game_engine_fallido_termina_en_codigo_9(
    tmp_path: Path, sample_game: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = Project.create(tmp_path / "proj", sample_game)
    project.close()

    def fake_extract(project_obj, sdk=None):
        raise LinguaForgeError("No module named 'synthetic'")

    def fake_materialize(game_root, destination):
        path = Path(destination)
        path.mkdir(parents=True, exist_ok=True)
        (path / "renpy.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        return path

    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.materialize_game_engine_sdk",
        fake_materialize,
    )
    err = io.StringIO()
    with redirect_stderr(err):
        code = main(
            ["extract", "--project", str(tmp_path / "proj"), "--game-engine"]
        )
    assert code == 9
    assert err.getvalue().count("Estrategias probadas") == 1
