"""Comprobaciones del material del port fuera de Windows."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = ROOT.parent / "port windows"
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
