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


def test_ast_dump_creates_units_and_translation_file(
    tmp_path: Path, monkeypatch
) -> None:
    root = tmp_path / "juego"
    (root / "game").mkdir(parents=True)
    (root / "game" / "script.rpyc").write_bytes(b"x")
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
                }
            ),
            encoding="utf-8",
        )
        return SimpleNamespace(stderr="")

    monkeypatch.setattr(extractor, "run", fake_run)
    units = _extract_rpyc_units(
        root, tmp_path / "sdk", workspace, "spanish", 30, []
    )
    assert len(units) == 2
    dialogue = [unit for unit in units if unit.kind == "dialogue"]
    menu = [unit for unit in units if unit.kind == "string"]
    assert len(dialogue) == 1
    assert dialogue[0].id == "start_abc#0"
    assert dialogue[0].source == "Hello"
    assert menu[0].source == "Synthetic Menu Choice"
    assert menu[0].id.startswith("strings#")
    generated = workspace / "tl_generated" / "spanish" / "rpyc_dump.rpy"
    text = generated.read_text(encoding="utf-8")
    assert "translate spanish start_abc:" in text
    assert "e \"Hello\"" in text
    assert not (workspace / "rpyc_dump").exists()

    target = tmp_path / "inyectado"
    (target / "game").mkdir(parents=True)
    target_units = [
        extractor.TranslationUnit(
            id=units[0].id,
            source=units[0].source,
            target="Hola",
            status=extractor.UnitStatus.MT,
            kind="dialogue",
        ),
        extractor.TranslationUnit(
            id=menu[0].id,
            source=menu[0].source,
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
        '    menu:\n'
        '        "Synthetic Menu Choice":\n'
        '            return\n',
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
    (game / "script.rpy").unlink()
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
    assert (workspace / "tl_generated" / "spanish" / "rpyc_dump.rpy").is_file()


def test_translate_identifier_fallback(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "juego"
    (root / "game").mkdir(parents=True)
    (root / "game" / "script.rpyc").write_bytes(b"x")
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
    after = {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }
    assert after == before
