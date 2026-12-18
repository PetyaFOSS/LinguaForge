"""doctor-game: informe de estructura sin escribir en el juego."""

from __future__ import annotations

import hashlib
import json
import pickle
import zlib
from pathlib import Path

from linguaforge.cli import main
from linguaforge.core.models import TranslationUnit
from linguaforge.plugins.renpy.archives import partial_extraction_warnings
from linguaforge.plugins.renpy.game_report import build_report
from linguaforge.plugins.renpy.injector import _archive_has_language


def build_rpa(path: Path, files: dict[str, bytes]) -> None:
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
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        header + bytes(data) + zlib.compress(pickle.dumps(index, protocol=4))
    )


def tree_state(root: Path) -> dict[str, tuple[int, str]]:
    state: dict[str, tuple[int, str]] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            state[path.relative_to(root).as_posix()] = (
                path.stat().st_size,
                hashlib.sha256(path.read_bytes()).hexdigest(),
            )
    return state


def test_loose_rpy_and_encoding(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_bytes(
        b"\xef\xbb\xbfinit python:\r\n    import saga\r\n"
    )
    (game / "options.rpy").write_text(
        'define config.force_archives = True\n'
        'define config.default_language = "spanish"\n',
        encoding="utf-8",
    )
    report = build_report(tmp_path)
    assert report["verdict"]["label"] == "modulos_propios_sospechosos"
    assert report["script_root"] == "game"
    assert report["script_root_is_game"] is True
    assert report["loose_scripts"]["rpy"] == 2
    assert report["encoding"]["with_bom"] == 1
    assert report["encoding"]["with_crlf"] == 1
    assert report["config"]["force_archives"] is True
    assert report["config"]["default_language"] == "spanish"
    assert "saga" in report["suspicious"]["imports"]["unknown"]


def test_rpa_with_rpy_and_translations(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    build_rpa(
        game / "archive.rpa",
        {
            "script.rpy": b"label start:\n    return\n",
            "tl/spanish/common.rpy": b"translate spanish strings:\n",
            "tl/spanish/script.rpyc": b"x",
        },
    )
    report = build_report(tmp_path)
    assert report["verdict"]["label"] == "rpa_con_rpy"
    archive = report["archives"][0]
    assert archive["version"] == "RPA-3"
    assert archive["by_extension"][".rpy"] == 2
    assert archive["by_extension"][".rpyc"] == 1
    assert report["translations"]["archives"] == {"spanish": 2}


def test_rpa_only_rpyc(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    build_rpa(game / "archive.rpa", {"script.rpyc": b"x"})
    report = build_report(tmp_path)
    assert report["verdict"]["label"] == "rpa_solo_rpyc"
    assert report["archives"][0]["rpyc_without_rpy"] == 1


def test_only_loose_rpyc(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpyc").write_bytes(b"x")
    report = build_report(tmp_path)
    assert report["verdict"]["label"] == "solo_rpyc"
    assert report["loose_scripts"]["rpyc_without_rpy"] == 1


def test_data_folder_instead_of_game(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    (data / "script.rpy").write_text("label start:\n    return\n", encoding="utf-8")
    (data / "script.rpyc").write_bytes(b"x")
    report = build_report(tmp_path)
    assert report["script_root"] == "data"
    assert report["script_root_is_game"] is False
    units = [
        TranslationUnit(id="u1", source="texto", origin="data/script.rpy")
    ]
    assert partial_extraction_warnings(units, data) == []
    common_units = [
        TranslationUnit(id="u2", source="texto", origin="renpy/common/00keymap.rpy")
    ]
    assert partial_extraction_warnings(common_units, data)


def test_nested_rpa_and_archive_language_diagnostic(tmp_path: Path) -> None:
    game = tmp_path / "game"
    build_rpa(
        game / "sub" / "archive.rpa",
        {"tl/spanish/common.rpy": b"x", "script.rpy": b"x"},
    )
    report = build_report(tmp_path)
    assert report["archives"][0]["path"] == "game/sub/archive.rpa"
    # Corregido: también busca .rpa anidados bajo la carpeta de scripts.
    assert _archive_has_language(tmp_path, "spanish") is True


def test_json_is_deterministic_and_read_only(tmp_path: Path, capsys) -> None:
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text("label start:\n    return\n", encoding="utf-8")
    before = tree_state(tmp_path)
    assert main(["doctor-game", str(tmp_path), "--json"]) == 0
    first = capsys.readouterr().out
    assert main(["doctor-game", str(tmp_path), "--json"]) == 0
    second = capsys.readouterr().out
    assert first == second
    data = json.loads(first)
    assert data["schema"] == 1
    assert list(data)[0] == "archives"  # sort_keys=True
    assert tree_state(tmp_path) == before


def test_invalid_path_returns_2(tmp_path: Path, capsys) -> None:
    assert main(["doctor-game", str(tmp_path / "no-existe")]) == 2
    assert "no existe" in capsys.readouterr().err


def test_one_trivial_rpy_with_compiled_scripts_is_solo_rpyc(
    tmp_path: Path,
) -> None:
    game = tmp_path / "game"
    (game / "WITHBLINK").mkdir(parents=True)
    (game / "WITHBLINK" / "WITHBLINK.rpy").write_text(
        "# trivial\n", encoding="utf-8"
    )
    for name in ("script.rpyc", "options.rpyc"):
        (game / name).write_bytes(b"x")
    report = build_report(tmp_path)
    assert report["verdict"]["label"] == "solo_rpyc"
    assert report["verdict"]["support"] == "parcial"


def test_known_tool_does_not_activate_own_module_label(
    tmp_path: Path,
) -> None:
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text("label start:\n    return\n", encoding="utf-8")
    (game / "rpatool.py").write_text("import sys\n", encoding="utf-8")
    report = build_report(tmp_path)
    assert report["verdict"]["label"] == "directo"
    assert report["suspicious"]["known_tools"] == ["game/rpatool.py"]
    assert report["suspicious"]["suspicious"] is False
    assert "no son visibles" in report["suspicious"]["imports_note"]


def test_font_coverage_reports_missing_spanish(tmp_path: Path) -> None:
    from test_fonts import SPANISH_CHARS, _cmap_format_4, _cmap_format_12

    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text("label start:\n    return\n", encoding="utf-8")
    (game / "ok.ttf").write_bytes(_cmap_format_4(SPANISH_CHARS))
    (game / "bad.ttf").write_bytes(
        _cmap_format_4(SPANISH_CHARS.replace("ñ", "").replace("¿", ""))
    )
    build_rpa(
        game / "fonts.rpa",
        {
            "font/packed.ttf": _cmap_format_12(
                SPANISH_CHARS.replace("ü", "")
            )
        },
    )

    report = build_report(tmp_path)
    assert report["fonts"] == {"ttf": 3, "otf": 0, "ttc": 0}
    coverage = report["font_coverage"]
    assert coverage["checked"] == 3
    assert coverage["ok"] == 1
    by_name = {item["name"]: item for item in coverage["missing"]}
    assert by_name["bad.ttf"]["missing"] == "ñ¿"
    assert by_name["packed.ttf"]["missing"] == "ü"
    assert by_name["packed.ttf"]["location"].startswith("game/fonts.rpa::")
    assert coverage["unavailable"] == []
    from linguaforge.plugins.renpy.game_report import render_text

    rendered = render_text(report)
    assert "Fuentes que no cubren el español: 2 de 3" in rendered
    assert "| bad.ttf |" in rendered


def test_font_coverage_marks_unreadable_fonts(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text("label start:\n    return\n", encoding="utf-8")
    (game / "broken.ttf").write_bytes(b"not a font")
    report = build_report(tmp_path)
    assert report["font_coverage"]["missing"] == []
    assert report["font_coverage"]["unavailable"][0]["name"] == "broken.ttf"
    from linguaforge.plugins.renpy.game_report import render_text

    assert "Fuentes no legibles: broken.ttf" in render_text(report)


def test_rpa1_is_reported_and_counted(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.rpa_extractor import write_archive

    game = tmp_path / "game"
    game.mkdir()
    write_archive(
        game / "archive.rpa",
        {
            "script.rpy": b'label start:\n    "Hi"\n',
            "tl/spanish/common.rpy": b'translate spanish strings:\n',
        },
        version="RPA-1.0",
    )
    report = build_report(tmp_path)
    assert report["archives"][0]["version"] == "RPA-1"
    assert report["archives"][0]["entries"] == 2
    assert report["translations"]["archives"] == {"spanish": 1}


def test_rpa_variants_are_reported_and_detected(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.rpa_extractor import read_header, write_archive

    game = tmp_path / "game"
    game.mkdir()
    path = game / "archive.pak"
    write_archive(
        path,
        {
            "script.rpy": b'label start:\n    "Hola"\n',
            "tl/spanish/common.rpy": b"translate spanish strings:\n",
        },
    )
    raw = path.read_bytes().replace(b"RPA-3.0 ", b"RPA-3.2 ", 1)
    path.write_bytes(raw)
    assert read_header(path).version == "RPA-3.2"
    report = build_report(tmp_path)
    assert report["archives"][0]["version"] == "RPA-3.2"
    assert report["archives"][0]["entries"] == 2
    assert report["translations"]["archives"] == {"spanish": 1}


def test_archive_has_language_detects_renamed_archive(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.rpa_extractor import write_archive

    game = tmp_path / "game"
    write_archive(
        game / "sub" / "extra.pak",
        {"tl/spanish/script.rpy": b"translate spanish x:\n"},
    )
    assert _archive_has_language(tmp_path, "spanish") is True
    assert _archive_has_language(tmp_path, "french") is False
