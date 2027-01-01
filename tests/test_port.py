"""Comprobaciones del material del port fuera de Windows."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PORT = (
    ROOT.parent / "port windows"
    if (ROOT.parent / "port windows").is_dir()
    else ROOT / "port windows"
)
BACKEND = PORT / "launchers" / "gui_backend.py"
BAT = PORT / "launchers" / "jugar_es.bat"


def test_windows_gui_backend_lists_pairs_without_bash() -> None:
    if not BACKEND.is_file():
        return
    completed = subprocess.run(
        [sys.executable, str(BACKEND), "--list-pairs"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0
    assert "en|es|spanish" in completed.stdout
    assert "ru|es|spanish" in completed.stdout


def test_jugar_es_bat_sets_language_and_relative_path() -> None:
    if not BAT.is_file():
        return
    text = BAT.read_text(encoding="utf-8")
    assert "RENPY_LANGUAGE=spanish" in text
    assert "%~dp0" in text
    assert "C:\\" not in text


def test_install_models_python_dry_run() -> None:
    script = ROOT / "scripts" / "install_models.py"
    completed = subprocess.run(
        [
            sys.executable,
            str(script),
            "--model",
            "base",
            "--dry-run",
            "--dir",
            str(ROOT / "modelos-prueba"),
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0
    assert "no se descargó nada" in completed.stdout
    assert not (ROOT / "modelos-prueba").exists()


def test_entrypoint_backend_contract_without_bash() -> None:
    entry = PORT / "launchers" / "entrypoint.py"
    if not entry.is_file() or not BACKEND.is_file():
        return
    completed = subprocess.run(
        [
            sys.executable,
            str(entry),
            "--backend",
            str(BACKEND),
            "--list-engines",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0
    assert "argos|" in completed.stdout


def test_backend_writes_unix_launcher_for_multiplatform_copy(tmp_path: Path) -> None:
    if not BACKEND.is_file():
        return
    import importlib.util

    spec = importlib.util.spec_from_file_location("lf_gui_backend", BACKEND)
    assert spec is not None and spec.loader is not None
    backend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backend)

    copy = tmp_path / "Demo_es"
    copy.mkdir()
    (copy / "Demo.exe").write_bytes(b"MZ")
    launcher = copy / "Demo.sh"
    launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    launcher.chmod(0o644)
    native = copy / "lib" / "linux-x86_64" / "Demo"
    native.parent.mkdir(parents=True)
    native.write_bytes(b"\x7fELF")
    native.chmod(0o644)

    wrapper = backend._write_launcher(copy, "spanish")
    assert wrapper.name == "jugar_es.bat"

    unix = copy / "jugar_es.sh"
    assert unix.is_file()
    assert os.access(unix, os.X_OK)
    text = unix.read_text(encoding="utf-8")
    assert "export RENPY_LANGUAGE=spanish" in text
    assert "chmod +x ./Demo.sh" in text
    assert "exec ./Demo.sh" in text

    bat = wrapper.read_text(encoding="utf-8")
    assert "RENPY_LANGUAGE=spanish" in bat
    assert "Demo.exe" in bat


def test_backend_rejects_missing_required_paths() -> None:
    if not BACKEND.is_file():
        return
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("LF_")
    }
    completed = subprocess.run(
        [sys.executable, str(BACKEND)],
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )
    assert completed.returncode == 2
    assert "ERROR 2" in completed.stderr


def test_backend_refuses_copy_equal_to_game(tmp_path: Path) -> None:
    if not BACKEND.is_file():
        return
    import importlib.util

    spec = importlib.util.spec_from_file_location("lf_gui_backend2", BACKEND)
    assert spec is not None and spec.loader is not None
    backend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backend)
    game = tmp_path / "juego"
    (game / "game").mkdir(parents=True)
    with pytest.raises(ValueError):
        backend._copy_game(game, game)
    assert (game / "game").is_dir()


def test_entrypoint_rejects_backend_without_path() -> None:
    entry = PORT / "launchers" / "entrypoint.py"
    if not entry.is_file():
        return
    completed = subprocess.run(
        [sys.executable, str(entry), "--backend"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 2
    assert "backend" in completed.stderr


def test_backend_verify_prefers_game_engine_when_selected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    if not BACKEND.is_file():
        return
    import importlib.util

    spec = importlib.util.spec_from_file_location("lf_gui_backend3", BACKEND)
    assert spec is not None and spec.loader is not None
    backend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backend)

    copy = tmp_path / "Demo_es"
    (copy / "game").mkdir(parents=True)
    (copy / "renpy").mkdir()
    (copy / "renpy" / "__init__.py").write_text(
        "version_tuple = (8, 0, 3)\n", encoding="utf-8"
    )
    (copy / "lib").mkdir()
    marker = tmp_path / "native_lint.log"
    launcher = copy / "Demo.sh"
    launcher.write_text(
        "#!/bin/sh\n"
        'printf \'%s\\n\' "$*" >> "$NATIVE_LINT_CALLS"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    bad_sdk = tmp_path / "sdk"
    bad_sdk.mkdir()
    bad_launcher = bad_sdk / "renpy.sh"
    bad_launcher.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    bad_launcher.chmod(0o755)
    monkeypatch.setenv("LF_GAME_ENGINE", "1")
    monkeypatch.setenv("NATIVE_LINT_CALLS", str(marker))
    assert backend._verify(bad_sdk, copy) == 0
    assert "lint" in marker.read_text(encoding="utf-8")
