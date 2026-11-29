"""Pruebas del extractor RPA-2.0/3.0 y del flujo con juegos empaquetados."""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import shutil
import subprocess
import zlib
from collections import Counter
from pathlib import Path

import pytest

from linguaforge.cli import main
from linguaforge.plugins.renpy.rpa_extractor import (
    RpaError,
    extract,
    read_entry,
    read_header,
    read_index,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "renpy_rpa_game"
SAMPLE = ROOT / "tests" / "fixtures" / "renpy_sample_game"
RPA = FIXTURE / "game" / "archive.rpa"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_rpa(
    path: Path,
    files: dict[str, bytes],
    *,
    version: str = "RPA-3.0",
    key: int = 0xDEADBEEF,
) -> None:
    if version == "RPA-3.0":
        header = f"RPA-3.0 {'0' * 16} {key:08x}\n".encode("ascii")
    elif version == "RPA-2.0":
        header = f"RPA-2.0 {'0' * 16}\n".encode("ascii")
    else:
        raise ValueError(version)
    header_len = len(header)
    data = bytearray()
    index: dict[str, list[tuple[int, int]]] = {}
    for name, content in files.items():
        offset = header_len + len(data)
        data.extend(content)
        if version == "RPA-3.0":
            index[name] = [(offset ^ key, len(content) ^ key)]
        else:
            index[name] = [(offset, len(content))]
    index_offset = header_len + len(data)
    compressed = zlib.compress(pickle.dumps(index, protocol=4))
    if version == "RPA-3.0":
        header = f"RPA-3.0 {index_offset:016x} {key:08x}\n".encode("ascii")
    else:
        header = f"RPA-2.0 {index_offset:016x}\n".encode("ascii")
    path.write_bytes(header + bytes(data) + compressed)


def test_rpa3_header_and_index() -> None:
    header = read_header(RPA)
    assert header.version == "RPA-3.0"
    assert header.key == 0xDEADBEEF
    assert header.index_offset > 0
    index = read_index(RPA)
    assert len(index) == 7
    assert index["script.rpy"].size == (SAMPLE / "game" / "script.rpy").stat().st_size
    assert index["script.rpyc"].size > 0
    assert "tl/spanish/priority.rpy" in index


def test_rpa_read_entry_matches_source_file() -> None:
    index = read_index(RPA)
    content = read_entry(RPA, index["script.rpy"])
    assert content == (SAMPLE / "game" / "script.rpy").read_bytes()


def test_rpa3_extract_selected(tmp_path: Path) -> None:
    files = extract(
        RPA,
        tmp_path,
        suffixes=(".rpy", ".rpyc", ".rpym", ".rpymc"),
    )
    assert len(files) == 7
    assert (tmp_path / "script.rpy").read_bytes() == (
        SAMPLE / "game" / "script.rpy"
    ).read_bytes()
    assert (tmp_path / "script.rpyc").is_file()
    assert (tmp_path / "tl" / "spanish" / "priority.rpy").read_bytes() == (
        b"# RPA_MARKER\n"
    )


def test_rpa3_skips_path_traversal(tmp_path: Path) -> None:
    archive = tmp_path / "evil.rpa"
    build_rpa(archive, {"safe.txt": b"ok", "../evil.txt": b"bad"})
    destination = tmp_path / "out"
    warnings: list[str] = []
    files = extract(archive, destination, warnings=warnings)
    assert [path.name for path in files] == ["safe.txt"]
    assert (destination / "safe.txt").read_bytes() == b"ok"
    assert not (tmp_path / "evil.txt").exists()
    assert any("no segura" in warning for warning in warnings)


def test_rpa2_header_and_extract(tmp_path: Path) -> None:
    archive = tmp_path / "v2.rpa"
    build_rpa(archive, {"hello.txt": b"hola"}, version="RPA-2.0")
    header = read_header(archive)
    assert header.version == "RPA-2.0"
    assert header.key is None
    files = extract(archive, tmp_path / "v2out")
    assert [path.name for path in files] == ["hello.txt"]
    assert (tmp_path / "v2out" / "hello.txt").read_bytes() == b"hola"


def test_invalid_header(tmp_path: Path) -> None:
    archive = tmp_path / "bad.rpa"
    archive.write_bytes(b"NOT-RPA\n")
    with pytest.raises(RpaError):
        read_header(archive)


@pytest.mark.sdk
@pytest.mark.opus
def test_rpa_cli_flow_with_opus(
    tmp_path: Path, sdk_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    model = (
        Path.home()
        / ".local"
        / "share"
        / "linguaforge"
        / "models"
        / "opus-mt"
        / "opus-mt-en-es"
        / "model.bin"
    )
    if not model.is_file():
        pytest.skip("modelo OPUS-MT base no instalado")

    game = tmp_path / "game"
    shutil.copytree(FIXTURE, game)
    project = tmp_path / "project"
    rpa = game / "game" / "archive.rpa"
    before_copy = sha256(rpa)
    before_fixture = sha256(RPA)

    assert main(["init", str(game), "--project", str(project)]) == 0
    assert (
        main(["extract", "--project", str(project), "--sdk", str(sdk_path)])
        == 0
    )
    captured = capsys.readouterr()
    assert "Se extrajo archive.rpa" in captured.err
    assert "unidades: 334" in captured.out
    units_path = project / "units.json"
    data = json.loads(units_path.read_text(encoding="utf-8"))
    units = data["units"]
    assert len(units) == 334
    assert Counter(unit["kind"] for unit in units)["dialogue"] == 13
    assert any(str(unit.get("origin", "")).startswith("game/") for unit in units)
    assert not (project / "workspace" / "game_unpacked").exists()

    assert (
        main(
            [
                "translate",
                "--project",
                str(project),
                "--chain",
                "opus_mt,manual",
                "--offline",
            ]
        )
        == 0
    )
    captured = capsys.readouterr()
    assert "unidades: 334; con target: 334" in captured.out
    data = json.loads(units_path.read_text(encoding="utf-8"))
    units = data["units"]
    assert all(unit["status"] == "mt" for unit in units)
    assert all(unit.get("target") is not None for unit in units)
    assert all(unit.get("provider") == "opus_mt" for unit in units)

    assert main(["inject", "--project", str(project)]) == 0
    captured = capsys.readouterr()
    assert "archivos: 8" in captured.out
    tl = game / "game" / "tl" / "spanish_lf"
    assert tl.is_dir()
    assert len(sorted(tl.glob("*.rpy"))) == 7
    assert (tl / "zz_linguaforge_strings.rpy").is_file()
    assert (tl / "zz_linguaforge_lang.rpy").is_file()
    assert (tl / "zz_linguaforge_ui.rpy").is_file()
    forced = game / "game" / "zz_linguaforge_language.rpy"
    assert forced.is_file()
    assert 'os.environ["RENPY_LANGUAGE"] = "spanish_lf"' in forced.read_text(
        encoding="utf-8"
    )
    assert not (game / "game" / "tl" / "spanish").exists()
    assert sha256(rpa) == before_copy
    assert sha256(RPA) == before_fixture


@pytest.mark.sdk
def test_physical_tl_wins_over_rpa(tmp_path: Path, sdk_path: Path) -> None:
    game = tmp_path / "game"
    shutil.copytree(FIXTURE, game)
    rpa = game / "game" / "archive.rpa"
    before = sha256(rpa)
    physical = game / "game" / "tl" / "spanish" / "priority.rpy"
    physical.parent.mkdir(parents=True)
    physical.write_text("# PHYSICAL_MARKER\n", encoding="utf-8")
    probe = game / "game" / "priority_probe.rpy"
    probe.write_text(
        "init 999 python:\n"
        "    import os\n"
        '    _data = renpy.loader.load("tl/spanish/priority.rpy")\n'
        '    with open(os.environ["LF_PRIORITY_FILE"], "wb") as _f:\n'
        "        _f.write(_data.read())\n",
        encoding="utf-8",
    )
    target = tmp_path / "priority.txt"
    env = {
        **os.environ,
        "SDL_VIDEODRIVER": "dummy",
        "SDL_AUDIODRIVER": "dummy",
        "LF_PRIORITY_FILE": str(target),
    }
    completed = subprocess.run(
        [str(sdk_path / "renpy.sh"), str(game), "lint"],
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert completed.returncode == 0, completed.stderr[-1000:]
    content = target.read_text(encoding="utf-8")
    assert "PHYSICAL_MARKER" in content
    assert "RPA_MARKER" not in content
    assert sha256(rpa) == before


def test_rpa1_header_and_extract(tmp_path: Path) -> None:
    archive = tmp_path / "v1.rpa"
    build_rpa(archive, {"hola.txt": b"hola"}, version="RPA-2.0")
    raw = archive.read_bytes().replace(b"RPA-2.0 ", b"RPA-1.0 ", 1)
    archive.write_bytes(raw)
    header = read_header(archive)
    assert header.version == "RPA-1.0"
    assert header.key is None
    index = read_index(archive)
    assert read_entry(archive, index["hola.txt"]) == b"hola"


def test_write_and_rewrite_archive_are_safe(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.rpa_extractor import (
        rewrite_archive,
        write_archive,
    )

    source = tmp_path / "source.rpa"
    write_archive(
        source,
        {"a.txt": b"uno", "b.txt": b"dos"},
        version="RPA-2.0",
    )
    assert read_entry(source, read_index(source)["a.txt"]) == b"uno"
    before = source.read_bytes()

    destination = tmp_path / "destino.rpa"
    rewrite_archive(
        source,
        destination,
        {"a.txt": b"unos", "c.txt": b"tres"},
        version="RPA-2.0",
    )
    index = read_index(destination)
    assert read_entry(destination, index["a.txt"]) == b"unos"
    assert read_entry(destination, index["b.txt"]) == b"dos"
    assert read_entry(destination, index["c.txt"]) == b"tres"
    assert source.read_bytes() == before


def test_write_rpa1_roundtrip(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.rpa_extractor import write_archive

    archive = tmp_path / "uno.rpa"
    write_archive(archive, {"x.txt": b"x"}, version="RPA-1.0")
    assert read_header(archive).version == "RPA-1.0"
    assert read_entry(archive, read_index(archive)["x.txt"]) == b"x"
