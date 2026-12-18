"""Capa de portabilidad y comportamiento independiente de la plataforma."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from linguaforge import platform as port


def test_portable_dirs_and_fallback(tmp_path: Path, monkeypatch) -> None:
    portable = tmp_path / "portable"
    portable.mkdir()
    monkeypatch.setenv("LINGUAFORGE_PORTABLE", str(portable))
    assert port.projects_dir(windows=False) == portable / "proyectos"
    assert port.sdk_dir(windows=False) == portable / "sdks"
    assert port.models_dir(windows=False) == portable / "models"
    assert port.data_root(windows=False) == portable / "data"


def test_temp_root_is_never_hardcoded(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    tempfile.tempdir = None
    assert port.temp_root() == tmp_path
    created = port.make_temp("lf-test-")
    assert created.parent == tmp_path
    assert port.cleanup_temp(created, "lf-test-")
    assert not created.exists()


def test_temp_cleanup_rejects_outside_prefix(tmp_path: Path) -> None:
    outside = tmp_path / "otro"
    outside.mkdir()
    assert port.cleanup_temp(outside, "lf-test-") is False
    assert outside.exists()


def test_long_paths_are_only_prefixed_on_windows(tmp_path: Path) -> None:
    path = tmp_path / ("a" * 260)
    assert port.long_path(path, windows=False) == str(path)
    prefixed = port.long_path(path, windows=True)
    assert prefixed.startswith("\\\\?\\")


def test_windows_filename_validation() -> None:
    assert port.invalid_filename_reason("normal.rpy", windows=True) is None
    assert "reservado" in (port.invalid_filename_reason("CON", windows=True) or "")
    assert "carácter" in (
        port.invalid_filename_reason('a<b.rpy', windows=True) or ""
    )
    assert port.invalid_filename_reason("normal.rpy", windows=False) is None


def test_collision_groups() -> None:
    groups = port.collision_groups(
        [Path("Game/A.rpy"), Path("game/a.rpy"), Path("other.rpy")]
    )
    assert len(groups) == 1
    assert len(groups[0]) == 2


def test_engine_command_prefers_sdk_python_on_windows(tmp_path: Path) -> None:
    sdk = tmp_path / "sdk"
    (sdk / "lib" / "py3-win" ).mkdir(parents=True)
    python = sdk / "lib" / "py3-win" / "python.exe"
    python.write_bytes(b"")
    (sdk / "renpy.py").write_text("", encoding="utf-8")
    (sdk / "renpy.exe").write_bytes(b"")
    command = port.engine_command_prefix(sdk, windows=True)
    assert command == [str(python), str(sdk / "renpy.py")]


def test_engine_command_linux_is_unchanged(tmp_path: Path) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    launcher.write_text("#!/bin/sh\n", encoding="utf-8")
    assert port.engine_command_prefix(sdk, windows=False) == [str(launcher)]


def test_utf8_write_and_console_detection(tmp_path: Path) -> None:
    target = tmp_path / "salida.rpy"
    port.write_utf8(target, "áéíóúñ\n", newline="\n")
    assert target.read_bytes().decode("utf-8") == "áéíóúñ\n"
    assert port.console_needs_utf8("cp1252") is True
    assert port.console_needs_utf8("utf-8") is False


def test_atomic_replace_retries_permission_error(tmp_path, monkeypatch) -> None:
    from linguaforge import platform as portability

    source = tmp_path / "a"
    destination = tmp_path / "b"
    source.write_text("nuevo", encoding="utf-8")
    real_replace = portability.os.replace
    attempts = {"n": 0}

    def flaky(src, dst):
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise PermissionError(13, "Acceso denegado")
        return real_replace(src, dst)

    monkeypatch.setattr(portability.os, "replace", flaky)
    monkeypatch.setattr(portability.time, "sleep", lambda _seconds: None)
    portability.atomic_replace(source, destination)
    assert attempts["n"] == 3
    assert destination.read_text(encoding="utf-8") == "nuevo"


def test_cancel_process_falls_back_to_terminate(monkeypatch) -> None:
    from linguaforge import platform as portability

    class FakeProcess:
        def __init__(self) -> None:
            self.terminated = False

        def poll(self):
            return None

        def send_signal(self, sig):
            raise ValueError("sin grupo de consola")

        def terminate(self) -> None:
            self.terminated = True

    process = FakeProcess()
    monkeypatch.setattr(portability, "is_windows", lambda: True)
    portability.cancel_process(process)
    assert process.terminated is True
