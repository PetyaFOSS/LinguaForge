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
    looks_like_archive_file,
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


def _raw_archive(
    path: Path,
    files: dict[str, bytes],
    *,
    key: int | None = None,
    header: str = "RPA-3.0 {offset:016x} {key:08x}\n",
    offset_delta: int = 0,
    compress: bool = True,
    protocol: int = 4,
    placeholder_key: int | None = None,
) -> None:
    safe_key = 0 if key is None else key
    placeholder = header.format(offset=0, key=placeholder_key if placeholder_key is not None else safe_key)
    header_len = len(placeholder.encode("latin-1"))
    data = bytearray()
    index: dict[str, list[tuple]] = {}
    for name, content in files.items():
        offset = header_len + len(data)
        data.extend(content)
        if key is None:
            index[name] = [(offset, len(content))]
        else:
            index[name] = [(offset ^ key, len(content) ^ key)]
    index_offset = header_len + len(data) + offset_delta
    text = header.format(
        offset=index_offset, key=placeholder_key if placeholder_key is not None else safe_key
    )
    serialized = pickle.dumps(index, protocol=protocol)
    payload = zlib.compress(serialized) if compress else serialized
    path.write_bytes(text.encode("latin-1") + bytes(data) + payload)


def test_alt10_and_rpa40_variants(tmp_path: Path) -> None:
    key = 0x12345678
    hidden = key ^ 0xDABE8DF0
    alt = tmp_path / "alt.rpa"
    placeholder = f"ALT-1.0 {hidden:08x} {'0' * 16}\n".encode("ascii")
    data = b"alt-data"
    index = {"a.rpy": [(len(placeholder) ^ key, len(data) ^ key)]}
    offset = len(placeholder) + len(data)
    alt.write_bytes(
        f"ALT-1.0 {hidden:08x} {offset:016x}\n".encode("ascii")
        + data
        + zlib.compress(pickle.dumps(index, protocol=4))
    )
    assert read_header(alt).version == "ALT-1.0"
    assert read_entry(alt, read_index(alt)["a.rpy"]) == data

    rpa4 = tmp_path / "v4.rpa"
    _raw_archive(
        rpa4,
        {"script.rpy": b"v4-body"},
        key=0x42,
        header="RPA-4.0 {offset:016x} {key:08x} Made with Ren'Py.MY_HEADER\n",
        offset_delta=77,
    )
    assert read_header(rpa4).version == "RPA-4.0"
    assert read_entry(rpa4, read_index(rpa4)["script.rpy"]) == b"v4-body"


def test_rpa32_subkeys_and_custom_header_renamed(tmp_path: Path) -> None:
    k1, k2 = 0x11111111, 0x22222222
    key = k1 ^ k2
    path = tmp_path / "v32.rpa"
    _raw_archive(
        path,
        {"script.rpy": b"subkeys"},
        key=key,
        header=f"RPA-3.2 {{offset:016x}} deadbeef {k1:08x} {k2:08x}\n",
    )
    assert read_header(path).version == "RPA-3.2"
    assert read_entry(path, read_index(path)["script.rpy"]) == b"subkeys"

    custom = tmp_path / "archive.pak"
    _raw_archive(
        custom,
        {"x.rpy": b"custom"},
        key=0xCAFEBABE,
        header="MYMAGIC! {offset:016x} {key:08x}\n",
    )
    assert read_header(custom).version == "MYMAGIC!"
    assert looks_like_archive_file(custom) is True
    assert read_entry(custom, read_index(custom)["x.rpy"]) == b"custom"


def test_rpi_raw_embedded_and_paired_data(tmp_path: Path) -> None:
    files = {"z.rpy": b"zdata", "script.rpy": b"label start:\n    return\n"}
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
    assert len(compressed) == shift
    raw = tmp_path / "old.rpi"
    raw.write_bytes(compressed + b"".join(files.values()))
    assert read_header(raw).version == "RPA-1.0"
    assert read_entry(raw, read_index(raw)["z.rpy"]) == b"zdata"

    paired = tmp_path / "paired.rpi"
    data = b"paired-data"
    (tmp_path / "paired.rpa").write_bytes(data)
    paired.write_bytes(
        zlib.compress(
            pickle.dumps({"p.rpy": [(0, len(data))]}, protocol=4)
        )
    )
    assert read_entry(paired, read_index(paired)["p.rpy"]) == data


def test_uncompressed_index_and_protocol2_prefix(tmp_path: Path) -> None:
    raw = tmp_path / "raw.rpa"
    _raw_archive(
        raw,
        {"u.rpy": b"uncompressed"},
        key=None,
        header="RPA-2.0 {offset:016x}\n",
        compress=False,
    )
    assert read_entry(raw, read_index(raw)["u.rpy"]) == b"uncompressed"

    key = 0xDEADBEEF
    placeholder = f"RPA-3.0 {'0' * 16} {key:08x}\n".encode("ascii")
    payload = b"data"
    prefix = b"PRE-"
    index = {
        "p.rpy": [(len(placeholder) ^ key, len(payload) ^ key, prefix)]
    }
    offset = len(placeholder) + len(payload)
    path = tmp_path / "prefix.rpa"
    path.write_bytes(
        f"RPA-3.0 {offset:016x} {key:08x}\n".encode("ascii")
        + payload
        + zlib.compress(pickle.dumps(index, protocol=2))
    )
    assert read_entry(path, read_index(path)["p.rpy"]) == b"PRE-data"


def test_rpa_index_rejects_malicious_pickle(tmp_path: Path) -> None:
    class Evil:
        def __reduce__(self):
            import os

            return (os.system, ("echo bad",))

    path = tmp_path / "evil.rpa"
    placeholder = f"RPA-2.0 {'0' * 16}\n".encode("ascii")
    payload = zlib.compress(pickle.dumps({"x": Evil()}, protocol=4))
    path.write_bytes(
        f"RPA-2.0 {len(placeholder):016x}\n".encode("ascii") + payload
    )
    with pytest.raises(RpaError):
        read_index(path)


def test_extract_skips_windows_drive_paths(tmp_path: Path) -> None:
    archive = tmp_path / "drive.rpa"
    _raw_archive(
        archive,
        {"C:/evil.rpy": b"bad", "ok.rpy": b"ok"},
        key=None,
        header="RPA-2.0 {offset:016x}\n",
    )
    warnings: list[str] = []
    files = extract(archive, tmp_path / "out", warnings=warnings)
    assert [path.name for path in files] == ["ok.rpy"]
    assert any("no segura" in warning for warning in warnings)


def test_custom_magic_fixed_layout_and_swapped_fields(tmp_path: Path) -> None:
    key = 0x12345678
    data = b"magic-data"
    index = {"a.rpy": [(34 ^ key, len(data) ^ key)]}
    offset = 34 + len(data)
    magic = b"CUSTOM!!"
    path = tmp_path / "magic.pak"
    path.write_bytes(
        magic
        + f"{offset:016x} {key:08x}\n".encode("ascii")
        + data
        + zlib.compress(pickle.dumps(index, protocol=4))
    )
    assert read_header(path).index_offset == offset
    assert looks_like_archive_file(path) is True
    assert read_entry(path, read_index(path)["a.rpy"]) == data

    swapped = tmp_path / "swapped.rpa"
    index2 = {"b.rpy": [(34 ^ key, len(data) ^ key)]}
    offset2 = 34 + len(data)
    header = f"RPA-3.0 {key:016x} {offset2:08x}\n".encode("ascii")
    swapped.write_bytes(
        header + data + zlib.compress(pickle.dumps(index2, protocol=4))
    )
    assert read_entry(swapped, read_index(swapped)["b.rpy"]) == data


def test_renamed_raw_rpi_is_detected_and_read(tmp_path: Path) -> None:
    files = {"x.rpy": b"renamed-rpi"}
    shift = 0
    for _ in range(10):
        index = {"x.rpy": [(shift, len(files["x.rpy"]))]}
        compressed = zlib.compress(pickle.dumps(index, protocol=4))
        if len(compressed) == shift:
            break
        shift = len(compressed)
    path = tmp_path / "old.pak"
    path.write_bytes(compressed + files["x.rpy"])
    assert looks_like_archive_file(path) is True
    assert read_entry(path, read_index(path)["x.rpy"]) == b"renamed-rpi"


def test_gzip_compressed_rpi_index(tmp_path: Path) -> None:
    import gzip

    files = {"x.rpy": b"gzip-data"}
    shift = 0
    for _ in range(10):
        index = {"x.rpy": [(shift, len(files["x.rpy"]))]}
        compressed = gzip.compress(pickle.dumps(index, protocol=4))
        if len(compressed) == shift:
            break
        shift = len(compressed)
    path = tmp_path / "old.rpi"
    path.write_bytes(compressed + files["x.rpy"])
    assert read_header(path).version == "RPA-1.0"
    assert read_entry(path, read_index(path)["x.rpy"]) == b"gzip-data"
