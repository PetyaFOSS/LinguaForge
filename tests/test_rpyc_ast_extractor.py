"""Extracción de diálogo desde .rpyc mediante el AST del motor."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from linguaforge.plugins.renpy import extractor
from linguaforge.plugins.renpy.injector import inject
from linguaforge.plugins.renpy.extractor import (
    _extract_rpyc_units,
    _loose_rpyc_primary,
)


def _rpa(path: Path, files: dict[str, bytes]) -> None:
    import pickle
    import zlib

    key = 0x12345678
    header = f"RPA-3.0 {'0' * 16} {key:08x}\n".encode("ascii")
    data = bytearray()
    index: dict[str, list[tuple[int, int]]] = {}
    for name, content in files.items():
        offset = len(header) + len(data)
        data.extend(content)
        index[name] = [(offset ^ key, len(content) ^ key)]
    index_offset = len(header) + len(data)
    header = f"RPA-3.0 {index_offset:016x} {key:08x}\n".encode("ascii")
    path.write_bytes(
        header + bytes(data) + zlib.compress(pickle.dumps(index, protocol=4))
    )


def test_loose_rpyc_primary_and_packed_rpy_exclusion(tmp_path: Path) -> None:
    game = tmp_path / "juego" / "game"
    game.mkdir(parents=True)
    (game / "script.rpyc").write_bytes(b"x")
    assert _loose_rpyc_primary(game, []) is True

    with_rpy = tmp_path / "juego2" / "game"
    with_rpy.mkdir(parents=True)
    (with_rpy / "script.rpyc").write_bytes(b"x")
    _rpa(with_rpy / "archive.rpa", {"script.rpy": b"x"})
    assert _loose_rpyc_primary(with_rpy, [with_rpy / "archive.rpa"]) is False


def test_rpa_only_rpyc_ignores_tl_modules(tmp_path: Path) -> None:
    game = tmp_path / "juego" / "game"
    game.mkdir(parents=True)
    _rpa(
        game / "archive.rpa",
        {
            "game/script.rpyc": b"compiled",
            "tl/None/common.rpym": b"module",
            "tl/english/script.rpyc": b"translation",
        },
    )
    assert _loose_rpyc_primary(game, [game / "archive.rpa"]) is True


def test_ast_dump_creates_units_and_translation_file(
    tmp_path: Path, monkeypatch
) -> None:
    root = tmp_path / "juego"
    (root / "game").mkdir(parents=True)
    (root / "game" / "script.rpyc").write_bytes(b"x")
    (root / "game" / "words.txt").write_text(
        "# comentario\nhappiness,3,2,1\nsadness,3,1,2\n",
        encoding="utf-8",
    )
    workspace = tmp_path / "work"

    def fake_run(sdk, basedir, args, **kwargs):
        env = kwargs.get("env_extra") or {}
        target = Path(env["LF_DUMP_PATH"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(
                {
                    "say": [
                        {
                            "id": "start_abc",
                            "source": "Hello",
                            "who": "e",
                            "origin": "game/script.rpyc",
                            "line": 2,
                        }
                    ],
                    "menus": 1,
                    "menu_items": [
                        {
                            "source": "Synthetic Menu Choice",
                            "origin": "game/script.rpyc",
                            "line": 3,
                        }
                    ],
                    "strings": [
                        {
                            "source": "Synthetic screen text",
                            "origin": "game/screens.rpyc",
                            "line": 4,
                            "from": "screen",
                        }
                    ],
                    "data_files": ["words.txt"],
                }
            ),
            encoding="utf-8",
        )
        return SimpleNamespace(stderr="")

    monkeypatch.setattr(extractor, "run", fake_run)
    units = _extract_rpyc_units(
        root, tmp_path / "sdk", workspace, "spanish", 30, []
    )
    assert len(units) == 5
    dialogue = [unit for unit in units if unit.kind == "dialogue"]
    strings = [unit for unit in units if unit.kind == "string"]
    assert len(dialogue) == 1
    assert dialogue[0].id == "start_abc#0"
    assert dialogue[0].source == "Hello"
    sources = {unit.source for unit in strings}
    assert "Synthetic Menu Choice" in sources
    assert "Synthetic screen text" in sources
    assert "happiness" in sources
    assert "sadness" in sources
    assert all(unit.id.startswith("strings#") for unit in strings)
    generated = workspace / "tl_generated" / "spanish" / "rpyc_dump.rpy"
    text = generated.read_text(encoding="utf-8")
    assert "translate spanish start_abc:" in text
    assert "e \"Hello\"" in text
    assert not (workspace / "rpyc_dump").exists()

    target = tmp_path / "inyectado"
    (target / "game").mkdir(parents=True)
    menu = next(unit for unit in strings if unit.source == "Synthetic Menu Choice")
    target_units = [
        extractor.TranslationUnit(
            id=units[0].id,
            source=units[0].source,
            target="Hola",
            status=extractor.UnitStatus.MT,
            kind="dialogue",
        ),
        extractor.TranslationUnit(
            id=menu.id,
            source=menu.source,
            target="Elección sintética",
            status=extractor.UnitStatus.MT,
            kind="string",
        ),
    ]
    inject(target, target_units, workspace, {"overwrite": True})
    injected = (
        target / "game" / "tl" / "spanish" / "rpyc_dump.rpy"
    ).read_text(encoding="utf-8")
    assert "Hola" in injected
    zz = (target / "game" / "tl" / "spanish" / "zz_linguaforge_strings.rpy")
    assert zz.is_file()
    assert "Elección sintética" in zz.read_text(encoding="utf-8")
    ui_patch = target / "game" / "tl" / "spanish" / "zz_linguaforge_ui.rpy"
    assert ui_patch.is_file()
    assert "translate_string" in ui_patch.read_text(encoding="utf-8")


@pytest.mark.sdk
def test_real_sdk_compiled_rpyc_extraction(
    tmp_path: Path, sdk_path: Path
) -> None:
    root = tmp_path / "juego"
    game = root / "game"
    game.mkdir(parents=True)
    (game / "script.rpy").write_text(
        'label start:\n'
        '    "Hello from the AST."\n'
        '    $ renpy.notify(_("Notify probe text"))\n'
        '    $ ui.textbutton("Plain UI probe", clicked=None)\n'
        '    $ probe = renpy.file("words.txt").read()\n'
        '    menu:\n'
        '        "Synthetic Menu Choice":\n'
        '            return\n',
        encoding="utf-8",
    )
    (game / "screens.rpy").write_text(
        'screen ui_probe():\n'
        '    text _("Screen probe text")\n',
        encoding="utf-8",
    )
    (game / "words.txt").write_text(
        "# palabras\nhappiness,3,2,1\nsadness,3,1,2\n",
        encoding="utf-8",
    )
    (game / "options.rpy").write_text(
        'define config.name = "Probe Game"\n',
        encoding="utf-8",
    )
    completed = subprocess.run(
        [str(sdk_path / "renpy.sh"), str(root), "lint"],
        env={
            **os.environ,
            "SDL_VIDEODRIVER": "dummy",
            "SDL_AUDIODRIVER": "dummy",
        },
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    compiled = game / "script.rpyc"
    assert compiled.is_file()
    for source in game.glob("*.rpy"):
        source.unlink()
    workspace = tmp_path / "work"
    result = extractor.extract(
        root,
        workspace,
        {"sdk": str(sdk_path), "language_name": "spanish"},
    )
    dialogue = [unit for unit in result.units if unit.kind == "dialogue"]
    assert dialogue
    assert all("#" in unit.id for unit in dialogue)
    menus = [
        unit
        for unit in result.units
        if unit.kind == "string"
        and "menú" in (unit.notes or "")
    ]
    assert menus
    assert all(unit.id.startswith("strings#") for unit in menus)
    sources = {unit.source for unit in result.units}
    assert "Screen probe text" in sources
    assert "Notify probe text" in sources
    assert "Plain UI probe" in sources
    assert "happiness" in sources
    assert "sadness" in sources
    assert "Probe Game" in sources
    assert (workspace / "tl_generated" / "spanish" / "rpyc_dump.rpy").is_file()


def test_ast_dump_collects_source_translation_maps(
    tmp_path: Path, monkeypatch
) -> None:
    root = tmp_path / "juego"
    (root / "game").mkdir(parents=True)
    (root / "game" / "script.rpyc").write_bytes(b"x")
    workspace = tmp_path / "work"

    def fake_run(sdk, basedir, args, **kwargs):
        env = kwargs.get("env_extra") or {}
        assert "english" in env.get("LF_DUMP_SOURCE_LANGS", "")
        target = Path(env["LF_DUMP_PATH"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(
                {
                    "say": [],
                    "translates": [],
                    "translations": [
                        {
                            "id": "start_abc",
                            "source": "Hello",
                            "origin": "tl/english/script.rpyc",
                        }
                    ],
                    "translate_strings": [
                        {
                            "old": "Привет",
                            "new": "Hello",
                            "origin": "tl/english/script.rpyc",
                        }
                    ],
                    "menus": 0,
                    "menu_items": [],
                    "strings": [],
                    "data_files": [],
                }
            ),
            encoding="utf-8",
        )
        return SimpleNamespace(stderr="")

    monkeypatch.setattr(extractor, "run", fake_run)
    units, maps = extractor._extract_rpyc_dump(
        root,
        tmp_path / "sdk",
        workspace,
        "spanish",
        30,
        [],
        source_langs=["en", "english"],
    )
    assert units == []
    assert maps["dialogue"]["start_abc#0"] == "Hello"
    assert maps["strings_by_source"]["Привет"] == ("Привет", "Hello")
    assert maps["files"] == 1


def test_translate_identifier_fallback(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "juego"
    (root / "game").mkdir(parents=True)
    (root / "game" / "script.rpyc").write_bytes(b"x")
    (root / "game" / "words.txt").write_text(
        "# comentario\nhappiness,3,2,1\nsadness,3,1,2\n",
        encoding="utf-8",
    )
    workspace = tmp_path / "work"

    def fake_run(sdk, basedir, args, **kwargs):
        target = Path((kwargs.get("env_extra") or {})["LF_DUMP_PATH"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(
                {
                    "say": [],
                    "translates": [
                        {
                            "id": "tr_abc",
                            "source": "Hello",
                            "who": "e",
                            "origin": "game/script.rpyc",
                        }
                    ],
                    "menus": 0,
                    "menu_items": [],
                }
            ),
            encoding="utf-8",
        )
        return SimpleNamespace(stderr="")

    monkeypatch.setattr(extractor, "run", fake_run)
    units = _extract_rpyc_units(
        root, tmp_path / "sdk", workspace, "spanish", 30, []
    )
    assert len(units) == 1
    assert units[0].id == "tr_abc#0"
    generated = workspace / "tl_generated" / "spanish" / "rpyc_dump.rpy"
    assert "translate spanish tr_abc:" in generated.read_text(encoding="utf-8")


def test_tolerant_modules_only_in_copy(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.workspace import build_game_copy

    root = tmp_path / "juego"
    (root / "game").mkdir(parents=True)
    (root / "game" / "script.rpy").write_text("label start:\n    return\n")
    before = {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }
    copied = build_game_copy(root, tmp_path / "work")
    installed = extractor._install_tolerant_modules(copied, ["saga"])
    assert installed == ["saga"]
    assert (copied / "python-packages" / "saga.py").is_file()
    assert not (root / "game" / "python-packages" / "saga.py").exists()
    broken = copied / "python-packages" / "saga.py"
    broken.write_text("raise ImportError('roto')\n", encoding="utf-8")
    extractor._install_tolerant_modules(copied, ["saga"])
    assert "_LinguaForgeStub" in broken.read_text(encoding="utf-8")
    after = {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }
    assert after == before


def test_data_string_candidates_filters_noise() -> None:
    from linguaforge.plugins.renpy.extractor import data_string_candidates

    text = (
        "# lista de palabras\n"
        "happiness,3,2,1\n"
        "sadness,3,1,2\n"
        "\n"
        "config=true\n"
        "12345,6,7,8\n"
        "Una línea de texto visible.\n"
    )
    assert data_string_candidates(text) == [
        "happiness",
        "sadness",
        "Una línea de texto visible.",
    ]


def test_source_translation_overlay_replaces_base_language(tmp_path: Path) -> None:
    from linguaforge.core.models import TranslationUnit, UnitStatus
    from linguaforge.plugins.renpy.extractor import (
        _unit_id_strings,
        apply_source_translation,
        source_translation_maps,
    )

    root = tmp_path / "juego"
    tl = root / "game" / "tl" / "english"
    tl.mkdir(parents=True)
    (tl / "script.rpy").write_text(
        'translate english start_abc:\n'
        '\n'
        '    # "Привет"\n'
        '    "Hello"\n'
        '\n'
        'translate english strings:\n'
        '\n'
        '    old "Привет"\n'
        '    new "Hello"\n'
        '\n'
        '    old "Только меню"\n'
        '    new "Menu only"\n',
        encoding="utf-8",
    )
    warnings: list[str] = []
    dialogue, by_id, by_source, files = source_translation_maps(
        root, "en", warnings
    )
    assert files == 1
    assert dialogue["start_abc#0"] == "Hello"
    assert by_source["Привет"][1] == "Hello"
    string_id = _unit_id_strings("Привет")
    units = [
        TranslationUnit(
            id="start_abc#0",
            source="Привет",
            kind="dialogue",
            status=UnitStatus.PENDING,
        ),
        TranslationUnit(
            id=string_id,
            source="Привет",
            kind="string",
            status=UnitStatus.PENDING,
        ),
        TranslationUnit(
            id="missing",
            source="Только русский",
            kind="dialogue",
            status=UnitStatus.PENDING,
        ),
    ]
    result = apply_source_translation(
        units, dialogue, by_id, by_source, "en", warnings
    )
    assert [unit.id for unit in result][:2] == [
        "start_abc#0",
        string_id,
    ]
    assert len(result) == 3
    assert result[0].source == "Hello"
    assert result[1].source == "Привет"
    assert result[1].mt_source == "Hello"
    extra = [unit for unit in result if unit.mt_source == "Menu only"]
    assert len(extra) == 1
    assert extra[0].source == "Только меню"
    assert extra[0].id == _unit_id_strings("Только меню")
    assert all(unit.target is None for unit in result)
    assert any("se omiten" in warning for warning in warnings)


def test_populate_dialogue_context_window() -> None:
    from linguaforge.core.models import TranslationUnit
    from linguaforge.plugins.renpy.extractor import _populate_dialogue_context

    units = [
        TranslationUnit(id="a", source="A", kind="dialogue", origin="file"),
        TranslationUnit(id="s", source="UI", kind="string", origin="file"),
        TranslationUnit(id="b", source="B", kind="dialogue", origin="file"),
        TranslationUnit(id="c", source="C", kind="dialogue", origin="file"),
    ]
    _populate_dialogue_context(units)
    assert units[0].context_prev is None
    assert units[0].context_next == "B"
    assert units[2].context_prev == "A"
    assert units[2].context_next == "C"
    assert units[3].context_prev == "A\nB"
    assert units[3].context_next is None


def test_rpyc_ast_overlay_extracts_custom_archive(
    tmp_path: Path, monkeypatch
) -> None:
    from linguaforge.plugins.renpy.rpa_extractor import write_archive

    root = tmp_path / "juego"
    game = root / "game"
    game.mkdir(parents=True)
    write_archive(
        game / "archive.pak",
        {"game/script.rpyc": b"compiled-bytes"},
    )
    workspace = tmp_path / "work"

    def fake_run(sdk, basedir, args, **kwargs):
        extracted = Path(basedir) / "game" / "script.rpyc"
        assert extracted.is_file()
        assert extracted.read_bytes() == b"compiled-bytes"
        target = Path((kwargs.get("env_extra") or {})["LF_DUMP_PATH"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps(
                {
                    "say": [
                        {
                            "id": "start_abc",
                            "source": "Overlay dialogue",
                            "who": "e",
                            "origin": "game/script.rpyc",
                            "line": 1,
                        }
                    ],
                    "menus": 0,
                    "menu_items": [],
                    "strings": [],
                    "data_files": [],
                }
            ),
            encoding="utf-8",
        )
        return SimpleNamespace(stderr="")

    monkeypatch.setattr(extractor, "run", fake_run)
    warnings: list[str] = []
    units = _extract_rpyc_units(
        root, tmp_path / "sdk", workspace, "spanish", 30, warnings
    )
    assert [unit.source for unit in units] == ["Overlay dialogue"]
    assert not any("no se pudo volcar" in warning for warning in warnings)
