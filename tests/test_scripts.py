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
    assert "Helsinki-NLP/opus-mt-ru-es" in completed.stderr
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


def fake_zenity_flow(
    tmp_path: Path,
    engine: str = "argos",
    install_answer: int = 1,
) -> tuple[Path, Path, dict[str, str], Path, Path]:
    game = prepare_game(tmp_path)
    sdk = fake_sdk(tmp_path)
    (game / "game" / "tl" / "None").mkdir(parents=True, exist_ok=True)

    bad_sdk = Path("/home/catp/proyectos/bloom_jugable")
    if not bad_sdk.is_dir() or (bad_sdk / "renpy.sh").is_file():
        bad_sdk = tmp_path / "bad_sdk"
        bad_sdk.mkdir()
    config_dir = tmp_path / "config" / "linguaforge"
    config_dir.mkdir(parents=True)
    (config_dir / "launcher.conf").write_text(f"SDK={bad_sdk}\n", encoding="utf-8")

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    zenity = bin_dir / "zenity"
    zenity.write_text(
        "#!/bin/sh\n"
        'printf \'%s\\n\' "$*" >> "$FAKE_ZENITY_LOG"\n'
        "case \"$*\" in\n"
        '  *"--file-selection"*)\n'
        "    case \"$*\" in\n"
        '      *"Carpeta del juego"*) printf \'%s\\n\' "$FAKE_GAME_BAD" ;;\n'
        '      *"Carpeta del SDK"*)\n'
        '        n=$(cat "$FAKE_SDK_COUNT" 2>/dev/null || echo 0)\n'
        "        n=$((n + 1))\n"
        '        printf \'%s\\n\' "$n" > "$FAKE_SDK_COUNT"\n'
        '        if [ "$n" -eq 1 ]; then printf \'%s\\n\' "$FAKE_GAME"; else printf \'%s\\n\' "$FAKE_SDK"; fi\n'
        "        ;;\n"
        "      *) exit 1 ;;\n"
        "    esac\n"
        "    ;;\n"
        '  *"--list"*"--radiolist"*) printf \'%s\\n\' "${FAKE_ENGINE:-argos}" ;;\n'
        '  *"--list"*"Idioma"*) printf \'%s\\n\' "Inglés → Español" ;;\n'
        '  *"--list"*"Método"*) printf \'%s\\n\' "Abrir selector" ;;\n'
        '  *"--list"*"Corregir carpeta"*) printf \'%s\\n\' "Usar la carpeta contenedora" ;;\n'
        '  *"--list"*"Confirmar"*) printf \'%s\\n\' "Continuar" ;;\n'
        '  *"--question"*"Instalar modelo OPUS-MT"*) exit "${FAKE_INSTALL_ANSWER:-1}" ;;\n'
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
        "LF_PROJECT": str(tmp_path / "project"),
        "LF_COPY": str(tmp_path / "copy"),
        "FAKE_GAME": str(game),
        "FAKE_GAME_BAD": str(game / "game" / "tl" / "None"),
        "FAKE_SDK": str(sdk),
        "FAKE_SDK_COUNT": str(tmp_path / "sdk_count"),
        "FAKE_ZENITY_LOG": str(log),
        "FAKE_ENGINE": engine,
        "FAKE_INSTALL_ANSWER": str(install_answer),
    }
    return game, sdk, env, log, config_dir


def _opus_model(variant: str) -> Path:
    base = Path.home() / ".local" / "share"
    name = "opus-mt-en-es" if variant == "base" else "opus-mt-tc-big-en-es"
    return base / "linguaforge" / "models" / "opus-mt" / name


def test_fake_zenity_folder_validation(tmp_path: Path) -> None:
    game, sdk, env, log, config_dir = fake_zenity_flow(tmp_path)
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
    assert "Paso 2 de 7" in text
    assert "Paso 3 de 7" in text
    assert "CARPETA DEL JUEGO" in text
    assert "CARPETA DEL SDK" in text
    assert "dentro de una carpeta game" in text
    assert "no puede ser la misma" in text
    assert "Confirmar carpeta del juego" in text
    assert "Confirmar SDK" in text
    radiolist_line = next(line for line in text.splitlines() if "--radiolist" in line)
    assert "--print-column=2" in radiolist_line
    assert "OPUS-MT base — disponible" in text
    assert "OPUS-MT big — no instalado" in text or "OPUS-MT big — disponible" in text
    default_dir = Path.home() / "proyectos"
    if not default_dir.is_dir():
        default_dir = Path.home()
    assert f"--filename={default_dir}/" in text
    conf = (config_dir / "launcher.conf").read_text(encoding="utf-8")
    assert f"GAME={game}" in conf
    assert f"SDK={sdk}" in conf
    bad_sdk = Path("/home/catp/proyectos/bloom_jugable")
    if not bad_sdk.is_dir() or (bad_sdk / "renpy.sh").is_file():
        bad_sdk = tmp_path / "bad_sdk"
    assert str(bad_sdk) not in conf
    assert "se descarta" in completed.stderr


@pytest.mark.opus
def test_fake_zenity_selects_opus_base(tmp_path: Path) -> None:
    if not (_opus_model("base") / "model.bin").is_file():
        pytest.skip("modelo OPUS-MT base no instalado")
    game, _sdk, env, log, _config = fake_zenity_flow(tmp_path, engine="opus_base")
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
    text = log.read_text(encoding="utf-8")
    assert "OPUS-MT base — disponible" in text
    assert "Motor: opus_base" in text
    assert not (tmp_path / "copy").exists()
    assert tree_hash(game) == before


def test_fake_zenity_offers_opus_install(tmp_path: Path) -> None:
    if (_opus_model("big") / "model.bin").is_file():
        pytest.skip("modelo OPUS-MT big ya instalado")
    game, _sdk, env, log, _config = fake_zenity_flow(
        tmp_path, engine="opus_big", install_answer=1
    )
    before = tree_hash(game)
    completed = subprocess.run(
        [str(GUI)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 5, completed.stderr
    text = log.read_text(encoding="utf-8")
    assert "OPUS-MT big — no instalado" in text
    assert "Instalar modelo OPUS-MT" in text
    assert "scripts/install_models.sh --model big" in text
    assert not (tmp_path / "copy").exists()
    assert tree_hash(game) == before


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


@pytest.mark.opus
def test_headless_with_opus_base(tmp_path: Path) -> None:
    if not (_opus_model("base") / "model.bin").is_file():
        pytest.skip("modelo OPUS-MT base no instalado")
    game = prepare_game(tmp_path)
    sdk = fake_sdk(tmp_path)
    env = gui_env(tmp_path, game, sdk)
    env["LF_ENGINE"] = "opus_base"
    before = tree_hash(game)
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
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
