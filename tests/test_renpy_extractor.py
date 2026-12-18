"""Extractor con un SDK falso que publica el golden real."""

from __future__ import annotations

import shutil
from pathlib import Path

from linguaforge.core.models import UnitStatus
from linguaforge.plugins.renpy.archives import PARTIAL_EXTRACTION_WARNING
from linguaforge.plugins.renpy.extractor import FONT_WARNING, extract
from linguaforge.plugins.renpy.tl_parser import parse

GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden" / "tl_spanish"
SAMPLE = Path(__file__).resolve().parent / "fixtures" / "renpy_sample_game"


def _fake_sdk(
    tmp_path: Path,
    files: tuple[str, ...] = (
        "common.rpy",
        "options.rpy",
        "screens.rpy",
        "script.rpy",
    ),
) -> Path:
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    copy_lines = "\n".join(
        f"  cp '{GOLDEN / name}' \"$1/game/tl/spanish/{name}\""
        for name in files
    )
    launcher.write_text(
        "#!/bin/sh\n"
        'if [ "$2" = "translate" ]; then\n'
        '  rm -rf "$1/game/tl/spanish"\n'
        '  mkdir -p "$1/game/tl/spanish"\n'
        f"{copy_lines}\n"
        "  exit 0\n"
        "fi\n"
        "echo \"Ren'Py 8.4.1.25072401\"\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    return sdk


def _golden_units() -> dict[str, object]:
    units = {}
    for path in sorted(GOLDEN.glob("*.rpy")):
        parsed = parse(path.read_text(encoding="utf-8"))
        for entry in parsed.entries:
            units.setdefault(entry.unit_id, entry)
    return units


def test_extract_with_fake_sdk(tmp_path: Path) -> None:
    sdk = _fake_sdk(tmp_path)
    workspace = tmp_path / "work"
    result = extract(
        SAMPLE,
        workspace,
        {"sdk": sdk, "include_common": True},
    )

    expected = _golden_units()
    assert len(result.units) == len(expected)
    assert {unit.id for unit in result.units} == set(expected)
    assert all(unit.status is UnitStatus.PENDING for unit in result.units)
    assert all(unit.target is None for unit in result.units)

    script_units = [
        unit for unit in result.units if unit.origin == "game/script.rpy:12"
    ]
    assert len(script_units) == 1
    unit = script_units[0]
    assert unit.kind == "dialogue"
    assert unit.speaker is None
    assert unit.source == "The vault door hums in the dark."

    assert (workspace / "tl_generated" / "spanish" / "script.rpy").is_file()
    assert FONT_WARNING in result.warnings


def test_extract_can_exclude_common(tmp_path: Path) -> None:
    sdk = _fake_sdk(tmp_path)
    result = extract(
        SAMPLE,
        tmp_path / "work",
        {"sdk": sdk, "include_common": False},
    )
    assert not any(unit.origin and unit.origin.startswith("renpy/common/") for unit in result.units)


def test_partial_extraction_warning_with_rpa_and_only_common(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    shutil.copytree(SAMPLE, game)
    (game / "game" / "archive.rpa").write_bytes(b"dummy")
    sdk = _fake_sdk(tmp_path, ("common.rpy",))

    result = extract(game, tmp_path / "work", {"sdk": sdk})

    assert result.units
    assert all(
        unit.origin and unit.origin.startswith("renpy/common/")
        for unit in result.units
    )
    assert PARTIAL_EXTRACTION_WARNING in result.warnings


def test_no_partial_warning_with_game_script_and_rpa(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    shutil.copytree(SAMPLE, game)
    (game / "game" / "archive.rpa").write_bytes(b"dummy")
    sdk = _fake_sdk(tmp_path, ("common.rpy", "script.rpy"))

    result = extract(game, tmp_path / "work", {"sdk": sdk})

    assert any(
        unit.origin and unit.origin.startswith("game/")
        for unit in result.units
    )
    assert PARTIAL_EXTRACTION_WARNING not in result.warnings


def test_no_partial_warning_without_rpa(tmp_path: Path) -> None:
    sdk = _fake_sdk(tmp_path, ("common.rpy",))

    result = extract(SAMPLE, tmp_path / "work", {"sdk": sdk})

    assert result.units
    assert PARTIAL_EXTRACTION_WARNING not in result.warnings


def test_partial_extraction_warning_with_rpyc_and_only_common(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    shutil.copytree(SAMPLE, game)
    (game / "game" / "script.rpyc").write_bytes(b"dummy")
    sdk = _fake_sdk(tmp_path, ("common.rpy",))

    result = extract(game, tmp_path / "work", {"sdk": sdk})

    assert result.units
    assert all(
        unit.origin and unit.origin.startswith("renpy/common/")
        for unit in result.units
    )
    assert PARTIAL_EXTRACTION_WARNING in result.warnings


def test_no_partial_warning_with_rpyc_and_game_script(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    shutil.copytree(SAMPLE, game)
    (game / "game" / "script.rpyc").write_bytes(b"dummy")
    sdk = _fake_sdk(tmp_path, ("common.rpy", "script.rpy"))

    result = extract(game, tmp_path / "work", {"sdk": sdk})

    assert any(
        unit.origin and unit.origin.startswith("game/")
        for unit in result.units
    )
    assert PARTIAL_EXTRACTION_WARNING not in result.warnings


def test_no_partial_warning_with_rpyc_only_under_tl(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    shutil.copytree(SAMPLE, game)
    compiled = game / "game" / "tl" / "english" / "script.rpyc"
    compiled.parent.mkdir(parents=True)
    compiled.write_bytes(b"dummy")
    sdk = _fake_sdk(tmp_path, ("common.rpy",))

    result = extract(game, tmp_path / "work", {"sdk": sdk})

    assert result.units
    assert PARTIAL_EXTRACTION_WARNING not in result.warnings


def test_no_partial_warning_without_rpa_or_rpyc(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    shutil.copytree(SAMPLE, game)
    sdk = _fake_sdk(tmp_path, ("common.rpy",))

    result = extract(game, tmp_path / "work", {"sdk": sdk})

    assert result.units
    assert PARTIAL_EXTRACTION_WARNING not in result.warnings


def test_partial_extraction_warning_without_units(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    shutil.copytree(SAMPLE, game)
    (game / "game" / "script.rpyc").write_bytes(b"dummy")
    sdk = _fake_sdk(tmp_path, ())

    result = extract(game, tmp_path / "work", {"sdk": sdk})

    assert not result.units
    assert PARTIAL_EXTRACTION_WARNING in result.warnings


def test_find_archives_detects_rpi_uppercase_and_custom(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.archives import find_archives
    from linguaforge.plugins.renpy.rpa_extractor import write_archive

    root = tmp_path / "juego"
    game = root / "game"
    (game / "sub").mkdir(parents=True)
    (game / "a.RPA").write_bytes(b"dummy")
    (game / "b.rpi").write_bytes(b"dummy")
    write_archive(game / "c.pak", {"x.rpy": b"x"})
    (game / "d.bin").write_bytes(b"\x89PNG\r\n\x1a\n")
    (game / "sub" / "e.rpa").write_bytes(b"dummy")
    names = {path.relative_to(game).as_posix() for path in find_archives(game)}
    assert names == {"a.RPA", "b.rpi", "c.pak", "sub/e.rpa"}


def test_extract_custom_archive_with_game_prefix_and_loose_priority(
    tmp_path: Path,
) -> None:
    from linguaforge.plugins.renpy.rpa_extractor import write_archive

    root = tmp_path / "juego"
    game = root / "game"
    game.mkdir(parents=True)
    (game / "script.rpy").write_text("Loose script\n", encoding="utf-8")
    write_archive(
        game / "archive.pak",
        {
            "game/script.rpy": b"Archive script\n",
            "game/extra.rpy": b'label extra:\n    "From archive"\n',
            "game/words.txt": b"extra\n",
        },
    )
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    launcher.write_text(
        "#!/bin/sh\n"
        'if [ "$2" = "translate" ]; then\n'
        '  mkdir -p "$1/game/tl/spanish"\n'
        '  out="$1/game/tl/spanish/script.rpy"\n'
        "  printf 'translate spanish start:\\n' > \"$out\"\n"
        '  if grep -q "Loose script" "$1/game/script.rpy" 2>/dev/null; then\n'
        "    printf '    # \"Loose wins\"\\n    \"Loose wins\"\\n' >> \"$out\"\n"
        "  fi\n"
        '  if [ -f "$1/game/extra.rpy" ]; then\n'
        "    printf 'translate spanish extra:\\n' >> \"$out\"\n"
        "    printf '    # \"From archive\"\\n    \"From archive\"\\n' >> \"$out\"\n"
        "  fi\n"
        "  exit 0\n"
        "fi\n"
        "echo \"Ren'Py 8.4.1.25072401\"\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    result = extract(
        root, tmp_path / "work", {"sdk": sdk, "include_common": False}
    )
    sources = {unit.source for unit in result.units}
    assert "Loose wins" in sources
    assert "From archive" in sources
    assert any("Se extrajo archive.pak" in warning for warning in result.warnings)


def test_extract_rpa1_rpi_archive_via_overlay(tmp_path: Path) -> None:
    import pickle
    import zlib

    root = tmp_path / "juego"
    game = root / "game"
    game.mkdir(parents=True)
    files = {"script.rpy": b'label start:\n    "From rpi"\n'}
    shift = 0
    for _ in range(10):
        index = {}
        position = shift
        for name, content in files.items():
            index[name] = [(position, len(content))]
            position += len(content)
        compressed = zlib.compress(pickle.dumps(index, protocol=4))
        if len(compressed) == shift:
            break
        shift = len(compressed)
    (game / "archive.rpi").write_bytes(compressed + b"".join(files.values()))
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    launcher.write_text(
        "#!/bin/sh\n"
        'if [ "$2" = "translate" ]; then\n'
        '  mkdir -p "$1/game/tl/spanish"\n'
        "  if grep -q 'From rpi' \"$1/game/script.rpy\" 2>/dev/null; then\n"
        "    printf 'translate spanish start:\\n    # \"From rpi\"\\n    \"From rpi\"\\n' > \"$1/game/tl/spanish/script.rpy\"\n"
        "  fi\n"
        "  exit 0\n"
        "fi\n"
        "echo \"Ren'Py 8.4.1.25072401\"\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    result = extract(
        root, tmp_path / "work", {"sdk": sdk, "include_common": False}
    )
    assert [unit.source for unit in result.units] == ["From rpi"]
    assert any("Se extrajo archive.rpi" in warning for warning in result.warnings)


def test_extract_accepts_game_folder_as_root(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.rpa_extractor import write_archive

    root = tmp_path / "game"
    root.mkdir()
    write_archive(
        root / "archive.rpa",
        {"script.rpy": b'label start:\n    "Inside game root"\n'},
    )
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    launcher.write_text(
        "#!/bin/sh\n"
        'if [ "$2" = "translate" ]; then\n'
        '  mkdir -p "$1/game/tl/spanish"\n'
        "  printf 'translate spanish start:\\n    # \"Inside game root\"\\n    \"Inside game root\"\\n' > \"$1/game/tl/spanish/script.rpy\"\n"
        "  exit 0\n"
        "fi\n"
        "echo \"Ren'Py 8.4.1.25072401\"\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    result = extract(
        root, tmp_path / "work", {"sdk": sdk, "include_common": False}
    )
    assert [unit.source for unit in result.units] == ["Inside game root"]
