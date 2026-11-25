"""Pruebas de los scripts nuevos de la Fase 10.0."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import time
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = [
    ROOT / "scripts" / "install_models.sh",
    ROOT / "scripts" / "linguaforge_gui.sh",
    ROOT / "scripts" / "lib" / "langs.sh",
]
GUI = ROOT / "scripts" / "linguaforge_gui.sh"
INSTALL = ROOT / "scripts" / "install_models.sh"
FIXTURE = ROOT / "tests" / "fixtures" / "renpy_sample_game"
GOLDEN = ROOT / "tests" / "fixtures" / "golden" / "tl_spanish"


def tree_hash(path: Path) -> str:
    digest = hashlib.sha256()
    for candidate in sorted(path.rglob("*")):
        if candidate.is_file():
            digest.update(str(candidate.relative_to(path)).encode("utf-8"))
            digest.update(candidate.read_bytes())
    return digest.hexdigest()


def prepare_game(root: Path) -> Path:
    game = root / "game"
    shutil.copytree(FIXTURE, game)
    launcher = game / "game.sh"
    launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    launcher.chmod(0o755)
    return game


def fake_sdk(root: Path) -> Path:
    sdk = root / "sdk"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    launcher.write_text(
        "#!/bin/sh\n"
        'if [ "$2" = "translate" ]; then\n'
        '  rm -rf "$1/game/tl/spanish"\n'
        '  mkdir -p "$1/game/tl"\n'
        f'  cp -a "{GOLDEN}" "$1/game/tl/spanish"\n'
        "  exit 0\n"
        "fi\n"
        'if [ "$2" = "lint" ]; then\n'
        "  exit 0\n"
        "fi\n"
        'echo "Ren\'Py 8.4.1.25072401"\n',
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    return sdk


def gui_env(root: Path, game: Path, sdk: Path) -> dict[str, str]:
    return {
        **os.environ,
        "LF_GAME": str(game),
        "LF_SDK": str(sdk),
        "LF_ENGINE": "argos",
        "LF_TARGET": "es",
        "LF_PROJECT": str(root / "project"),
        "LF_COPY": str(root / "copy"),
    }


def units_stats(project: Path) -> tuple[int, dict[str, int], int]:
    data = json.loads((project / "units.json").read_text(encoding="utf-8"))
    units = data["units"]
    status = Counter(str(unit.get("status")) for unit in units)
    targets = sum(1 for unit in units if unit.get("target") is not None)
    return len(units), dict(status), targets


def progress_values(stdout: str) -> list[int]:
    return [int(match.group(1)) for match in re.finditer(r"^PROGRESS (\d+) ", stdout, re.M)]


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda path: path.name)
def test_bash_syntax(script: Path) -> None:
    completed = subprocess.run(
        ["bash", "-n", str(script)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0, completed.stderr


@pytest.mark.skipif(shutil.which("shellcheck") is None, reason="shellcheck no instalado")
@pytest.mark.parametrize("script", SCRIPTS, ids=lambda path: path.name)
def test_shellcheck(script: Path) -> None:
    completed = subprocess.run(
        ["shellcheck", "-x", str(script)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr


def test_install_models_dry_run(tmp_path: Path) -> None:
    models = tmp_path / "models"
    log = tmp_path / "dry.log"
    env = {
        **os.environ,
        "LF_MODELS_OFFLINE": "1",
        "LF_MODELS_LOG": str(log),
    }
    completed = subprocess.run(
        [str(INSTALL), "--model", "all", "--dir", str(models), "--dry-run"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert "PROGRESS 0 " in completed.stdout
    assert "PROGRESS 100 " in completed.stdout
    assert "Helsinki-NLP/opus-mt-en-es" in completed.stderr
    assert "Helsinki-NLP/opus-mt-tc-big-en-es" in completed.stderr
    assert "CC-BY-4.0" in completed.stderr
    assert "desconocido" in completed.stderr
    assert not models.exists()
    assert not log.exists()


def test_headless_with_fake_sdk(tmp_path: Path) -> None:
    game = prepare_game(tmp_path)
    sdk = fake_sdk(tmp_path)
    before = tree_hash(game)
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=gui_env(tmp_path, game, sdk),
        capture_output=True,
        text=True,
        timeout=900,
    )
    assert completed.returncode == 0, completed.stderr
    assert tree_hash(game) == before
    total, status, targets = units_stats(tmp_path / "project")
    assert total == 334
    assert status.get("pending", 0) == 0
    assert status.get("error", 0) == 0
    assert targets == total
    values = progress_values(completed.stdout)
    assert values
    assert values == sorted(values)
    wrapper = tmp_path / "copy" / "jugar_es.sh"
    assert wrapper.is_file()
    text = wrapper.read_text(encoding="utf-8")
    assert "RENPY_LANGUAGE=spanish" in text
    assert "exec ./game.sh" in text
    assert (tmp_path / "copy" / "game" / "tl" / "spanish").is_dir()


def test_cancel_and_resume(tmp_path: Path) -> None:
    game = prepare_game(tmp_path)
    sdk = fake_sdk(tmp_path)
    before = tree_hash(game)
    env = gui_env(tmp_path, game, sdk)
    out = (tmp_path / "gui1.out").open("w", encoding="utf-8")
    err = (tmp_path / "gui1.err").open("w", encoding="utf-8")
    proc = subprocess.Popen(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        stdout=out,
        stderr=err,
        text=True,
    )
    interrupted = False
    deadline = time.time() + 180
    try:
        while time.time() < deadline and proc.poll() is None:
            try:
                total, status, _ = units_stats(tmp_path / "project")
            except Exception:
                time.sleep(0.5)
                continue
            translated = total - status.get("pending", 0)
            if 0 < translated < total:
                proc.send_signal(signal.SIGINT)
                interrupted = True
                break
            time.sleep(0.5)
        rc = proc.wait(timeout=120)
    finally:
        out.close()
        err.close()
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    assert interrupted is True
    assert rc != 0
    total, status, _ = units_stats(tmp_path / "project")
    translated = total - status.get("pending", 0)
    assert 0 < translated < total

    data = json.loads((tmp_path / "project" / "units.json").read_text(encoding="utf-8"))
    pre_hash = {
        unit["id"]: hashlib.sha256(str(unit["target"]).encode("utf-8")).hexdigest()
        for unit in data["units"]
        if unit.get("target") is not None
    }

    resumed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=900,
    )
    assert resumed.returncode == 0, resumed.stderr
    total, status, targets = units_stats(tmp_path / "project")
    assert status.get("pending", 0) == 0
    assert targets == total
    data = json.loads((tmp_path / "project" / "units.json").read_text(encoding="utf-8"))
    changed = sum(
        1
        for unit in data["units"]
        if unit["id"] in pre_hash
        and hashlib.sha256(str(unit["target"]).encode("utf-8")).hexdigest()
        != pre_hash[unit["id"]]
    )
    assert changed == 0
    assert tree_hash(game) == before
    assert (tmp_path / "copy" / "jugar_es.sh").is_file()


def test_fake_zenity_cancel_at_summary(tmp_path: Path) -> None:
    game = prepare_game(tmp_path)
    sdk = fake_sdk(tmp_path)
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    zenity = bin_dir / "zenity"
    zenity.write_text(
        "#!/bin/sh\n"
        'printf \'%s\\n\' "$*" >> "$FAKE_ZENITY_LOG"\n'
        "case \"$*\" in\n"
        '  *"--file-selection"*"--directory"*)\n'
        "    case \"$*\" in\n"
        '      *"Carpeta del juego"*) printf \'%s\\n\' "$FAKE_GAME" ;;\n'
        '      *"Carpeta del SDK"*) printf \'%s\\n\' "$FAKE_SDK" ;;\n'
        "      *) exit 1 ;;\n"
        "    esac\n"
        "    ;;\n"
        '  *"--list"*"--radiolist"*) printf \'%s\\n\' "argos" ;;\n'
        '  *"--list"*"Idioma"*) printf \'%s\\n\' "Inglés → Español" ;;\n'
        '  *"--question"*) exit 1 ;;\n'
        "  *) exit 0 ;;\n"
        "esac\n",
        encoding="utf-8",
    )
    zenity.chmod(0o755)
    log = tmp_path / "zenity.log"
    env = {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "XDG_CONFIG_HOME": str(tmp_path / "config"),
        "LF_GAME": str(game),
        "LF_SDK": str(sdk),
        "LF_COPY": str(tmp_path / "copy"),
        "LF_PROJECT": str(tmp_path / "project"),
        "FAKE_GAME": str(game),
        "FAKE_SDK": str(sdk),
        "FAKE_ZENITY_LOG": str(log),
    }
    before = tree_hash(game)
    completed = subprocess.run(
        [str(GUI)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert tree_hash(game) == before
    assert not (tmp_path / "copy").exists()
    text = log.read_text(encoding="utf-8")
    assert "--file-selection" in text
    assert "--radiolist" in text
    assert "--question" in text
    assert "no disponible (requiere Fase 10.1)" in text


@pytest.mark.sdk
def test_headless_with_real_sdk(tmp_path: Path, sdk_path: Path) -> None:
    game = prepare_game(tmp_path)
    before = tree_hash(game)
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=gui_env(tmp_path, game, sdk_path),
        capture_output=True,
        text=True,
        timeout=900,
    )
    assert completed.returncode == 0, completed.stderr
    assert tree_hash(game) == before
    total, status, targets = units_stats(tmp_path / "project")
    assert total > 0
    assert status.get("pending", 0) == 0
    assert targets == total
    wrapper = tmp_path / "copy" / "jugar_es.sh"
    assert wrapper.is_file()
    assert "RENPY_LANGUAGE=spanish" in wrapper.read_text(encoding="utf-8")
