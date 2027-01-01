"""Pruebas de los scripts nuevos de la Fase 10.0."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import signal
import sqlite3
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


def fake_sdk(root: Path, lint_mode: str = "ok") -> Path:
    sdk = root / "sdk"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    lint_body = "  exit 0\n"
    if lint_mode == "module":
        lint_body = (
            "  echo \"ModuleNotFoundError: No module named 'saga'\" >&2\n"
            "  exit 1\n"
        )
    elif lint_mode == "parse":
        lint_body = (
            "  echo 'ParseError: zz_linguaforge_strings.rpy:1: invalid syntax' >&2\n"
            "  exit 1\n"
        )
    elif lint_mode == "base_parse":
        lint_body = (
            "  echo 'File \"game/script/013fishingChristmas.rpy\", line 532: "
            "leading zeros in decimal integer literals are not permitted; "
            "use an 0o prefix for octal integers' >&2\n"
            "  exit 1\n"
        )
    elif lint_mode == "duplicate":
        lint_body = (
            "  echo \"A translation for 'x' already exists at game/tl/spanish.bak-20260101-010203/common.rpy:7\" >&2\n"
            "  exit 126\n"
        )
    elif lint_mode == "126":
        lint_body = (
            "  echo 'No se pudo ejecutar renpy.sh' >&2\n"
            "  exit 126\n"
        )
    launcher.write_text(
        "#!/bin/sh\n"
        'if [ "$2" = "translate" ]; then\n'
        '  rm -rf "$1/game/tl/spanish"\n'
        '  mkdir -p "$1/game/tl"\n'
        f'  cp -a "{GOLDEN}" "$1/game/tl/spanish"\n'
        "  exit 0\n"
        "fi\n"
        'if [ "$2" = "lint" ]; then\n'
        + lint_body
        + "fi\n"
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
        "XDG_STATE_HOME": str(root / "state"),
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


def test_headless_repairs_missing_exec_bit(tmp_path: Path) -> None:
    game = prepare_game(tmp_path)
    (game / "game.sh").chmod(0o644)
    sdk = fake_sdk(tmp_path)
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=gui_env(tmp_path, game, sdk),
        capture_output=True,
        text=True,
        timeout=900,
    )
    assert completed.returncode == 0, completed.stderr
    wrapper = tmp_path / "copy" / "jugar_es.sh"
    assert wrapper.is_file()
    text = wrapper.read_text(encoding="utf-8")
    assert "chmod +x ./game.sh" in text
    assert "exec ./game.sh" in text
    assert os.access(tmp_path / "copy" / "game.sh", os.X_OK)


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
    sdk_cancel: bool = False,
    reset_answer: int = 1,
) -> tuple[Path, Path, dict[str, str], Path, Path]:
    game = prepare_game(tmp_path)
    sdk = fake_sdk(tmp_path)
    (game / "game" / "tl" / "None").mkdir(parents=True, exist_ok=True)

    bad_sdk = tmp_path / "bad_sdk"
    bad_sdk.mkdir(exist_ok=True)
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
        '        if [ "${FAKE_SDK_CANCEL:-0}" = "1" ]; then exit 1; fi\n'
        '        n=$(cat "$FAKE_SDK_COUNT" 2>/dev/null || echo 0)\n'
        "        n=$((n + 1))\n"
        '        printf \'%s\\n\' "$n" > "$FAKE_SDK_COUNT"\n'
        '        if [ "$n" -eq 1 ]; then printf \'%s\\n\' "$FAKE_GAME"; else printf \'%s\\n\' "$FAKE_SDK"; fi\n'
        "        ;;\n"
        "      *) exit 1 ;;\n"
        "    esac\n"
        "    ;;\n"
        '  *"--list"*"--radiolist"*) printf \'%s\\n\' "${FAKE_ENGINE:-argos}" ;;\n'
        '  *"--list"*"Idioma"*) printf \'%s\\n\' "Inglés a Español" ;;\n'
        '  *"--list"*"Método"*) printf \'%s\\n\' "Abrir selector" ;;\n'
        '  *"--list"*"Corregir carpeta"*) printf \'%s\\n\' "Usar la carpeta contenedora" ;;\n'
        '  *"--list"*"Confirmar"*) printf \'%s\\n\' "Continuar" ;;\n'
        '  *"--question"*"Instalar modelo OPUS-MT"*) exit "${FAKE_INSTALL_ANSWER:-1}" ;;\n'
        '  *"--question"*"trabajo"*) exit "${FAKE_RESET_ANSWER:-1}" ;;\n'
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
        "FAKE_SDK_CANCEL": "1" if sdk_cancel else "0",
        "FAKE_RESET_ANSWER": str(reset_answer),
        "XDG_STATE_HOME": str(tmp_path / "state"),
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
        [str(GUI), "--wizard"],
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
    assert "OPUS-MT base - disponible" in text
    assert "OPUS-MT big - no instalado" in text or "OPUS-MT big - disponible" in text
    default_dir = Path.home() / "proyectos"
    if not default_dir.is_dir():
        default_dir = Path.home()
    assert f"--filename={default_dir}/" in text
    conf = (config_dir / "launcher.conf").read_text(encoding="utf-8")
    assert f"GAME={game}" in conf
    assert f"SDK={sdk}" in conf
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
        [str(GUI), "--wizard"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    text = log.read_text(encoding="utf-8")
    assert "OPUS-MT base - disponible" in text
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
        [str(GUI), "--wizard"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 5, completed.stderr
    text = log.read_text(encoding="utf-8")
    assert "OPUS-MT big - no instalado" in text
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


def fake_cli_flow(
    tmp_path: Path, mode: str = "ok", lint_mode: str = "ok"
) -> tuple[Path, dict[str, str], Path, Path]:
    game = prepare_game(tmp_path)
    sdk = fake_sdk(tmp_path, lint_mode=lint_mode)
    calls = tmp_path / "calls.log"
    tee = tmp_path / "tee.log"
    cli = tmp_path / "bin" / "linguaforge"
    cli.parent.mkdir()
    cli.write_text(
        "#!/bin/sh\n"
        "set -u\n"
        'cmd="$1"\n'
        "shift || true\n"
        'if [ "$cmd" = "--verbose" ]; then cmd="$1"; shift || true; fi\n'
        'printf \'%s\\n\' "$cmd" >> "$FAKE_CALLS"\n'
        'if [ -n "${FAKE_ARGS:-}" ]; then printf \'%s\\n\' "$*" >> "$FAKE_ARGS"; fi\n'
        'proj=""\n'
        "while [ $# -gt 0 ]; do\n"
        "  case \"$1\" in\n"
        '    --project) proj="$2"; shift 2 ;;\n'
        '    --sdk|--chain) shift 2 ;;\n'
        '    --*) shift ;;\n'
        "    *) shift ;;\n"
        "  esac\n"
        "done\n"
        'case "$cmd" in\n'
        "  doctor) printf 'Argos en a es: sí\\n'; exit 0 ;;\n"
        "  detect) printf 'renpy 0.95\\n'; exit 0 ;;\n"
        "  init)\n"
        '    mkdir -p "$proj/workspace"\n'
        "    printf '[project]\\nname = \"fake\"\\nengine = \"renpy\"\\nsource_lang = \"en\"\\ntarget_lang = \"es\"\\ngame_path = \"%s\"\\n' \"$FAKE_GAME\" > \"$proj/linguaforge.toml\"\n"
        "    printf '{\"schema\":1,\"engine\":\"renpy\",\"units\":[]}\\n' > \"$proj/units.json\"\n"
        "    exit 0 ;;\n"
        "  extract)\n"
        '    if [ "${FAKE_MODE:-ok}" = "zero" ]; then\n'
        "      printf 'aviso: SDK no pudo cargar el juego: No module named game_module\\n' >&2\n"
        "      printf 'error: El SDK falló con código 1.\\n' >&2\n"
        "      printf '{\"schema\":1,\"engine\":\"renpy\",\"units\":[]}\\n' > \"$proj/units.json\"\n"
        "      exit 0\n"
        "    fi\n"
        '    if [ "${FAKE_MODE:-ok}" = "fail" ]; then\n'
        "      printf 'boom desde extract\\n' | tee \"$FAKE_TEE\" >&2\n"
        "      exit 1\n"
        "    fi\n"
        '    mkdir -p "$proj/workspace/tl_generated/spanish"\n'
        "    printf 'translate spanish start:\\n    \\\"x\\\" \\\"\\\"\\n' > \"$proj/workspace/tl_generated/spanish/script.rpy\"\n"
        "    printf '{\"schema\":1,\"engine\":\"renpy\",\"units\":[{\"id\":\"u1\",\"source\":\"x\",\"target\":null,\"status\":\"pending\"}]}\\n' > \"$proj/units.json\"\n"
        "    exit 0 ;;\n"
        "  translate)\n"
        '    if [ "${FAKE_MODE:-ok}" = "slow" ]; then sleep "${FAKE_TRANSLATE_SLEEP:-3}"; fi\n'
        "    printf 'unidades: 1; con target: 1\\n'; exit 0 ;;\n"
        "  inject) mkdir -p \"$FAKE_COPY/game/tl/spanish\"; printf 'archivos: 1\\n'; exit 0 ;;\n"
        "esac\n"
        "exit 0\n",
        encoding="utf-8",
    )
    cli.chmod(0o755)
    env = {
        **gui_env(tmp_path, game, sdk),
        "LF_CLI": str(cli),
        "FAKE_CALLS": str(calls),
        "FAKE_TEE": str(tee),
        "FAKE_MODE": mode,
        "FAKE_GAME": str(tmp_path / "copy"),
        "FAKE_COPY": str(tmp_path / "copy"),
    }
    return cli, env, calls, tee


def test_project_with_only_logs_does_not_resume(tmp_path: Path) -> None:
    _cli, env, calls, _tee = fake_cli_flow(tmp_path)
    logs = tmp_path / "project" / "logs"
    logs.mkdir(parents=True)
    previous = logs / "anterior.log"
    previous.write_text("PROGRESS 1 antiguo\n", encoding="utf-8")

    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert "reanudando" not in completed.stderr.lower()
    stages = calls.read_text(encoding="utf-8").split()
    assert "init" in stages
    assert "extract" in stages
    assert "translate" in stages
    assert stages.index("init") < stages.index("extract") < stages.index("translate")
    assert previous.is_file()
    assert list(logs.glob("linguaforge_gui_*.log"))


def test_zero_units_stops_flow_and_shows_reason(tmp_path: Path) -> None:
    _cli, env, calls, _tee = fake_cli_flow(tmp_path, mode="zero")
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 9
    assert "ERROR 9" in completed.stderr
    assert "Juego no compatible" in completed.stderr
    assert "módulos propios" in completed.stderr
    stages = calls.read_text(encoding="utf-8").split()
    assert "translate" not in stages
    assert "inject" not in stages


def test_extract_failure_in_pipeline_reports_real_code(tmp_path: Path) -> None:
    _cli, env, calls, tee = fake_cli_flow(tmp_path, mode="fail")
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 1
    assert "ERROR 1" in completed.stderr
    assert "Error 0" not in completed.stderr
    assert "Éxito" not in completed.stderr
    assert tee.read_text(encoding="utf-8").strip() == "boom desde extract"
    stages = calls.read_text(encoding="utf-8").split()
    assert "translate" not in stages
    assert "inject" not in stages


def test_cancel_sdk_selector_exits_nonzero(tmp_path: Path) -> None:
    _game, _sdk, env, _log, _config = fake_zenity_flow(
        tmp_path, sdk_cancel=True
    )
    completed = subprocess.run(
        [str(GUI), "--wizard"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 130
    assert "Cancelado por el usuario" in completed.stderr
    assert "Error 0" not in completed.stderr
    assert not (tmp_path / "project").exists()


def test_incomplete_project_with_empty_units_restarts(tmp_path: Path) -> None:
    _cli, env, calls, _tee = fake_cli_flow(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    (project / "linguaforge.toml").write_text(
        '[project]\nname = "incompleto"\nengine = "renpy"\n'
        'source_lang = "en"\ntarget_lang = "es"\n'
        'game_path = "/tmp/incompleto"\n',
        encoding="utf-8",
    )
    (project / "units.json").write_text(
        '{"schema": 1, "engine": "renpy", "units": []}\n',
        encoding="utf-8",
    )
    (project / "workspace").mkdir()

    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert "reanudando" not in completed.stderr.lower()
    stages = calls.read_text(encoding="utf-8").split()
    assert stages.count("init") == 1
    assert stages.count("extract") == 1
    assert "translate" in stages
    assert "inject" in stages


def _project_with_work(tmp_path: Path, *, human_tm: bool = False) -> Path:
    project = tmp_path / "project"
    project.mkdir()
    (project / "linguaforge.toml").write_text(
        '[project]\nname = "con_trabajo"\nengine = "renpy"\n'
        'source_lang = "en"\ntarget_lang = "es"\n'
        'game_path = "/tmp/original"\n',
        encoding="utf-8",
    )
    (project / "units.json").write_text(
        json.dumps(
            {
                "schema": 1,
                "engine": "renpy",
                "units": [
                    {
                        "id": "u1",
                        "source": "x",
                        "target": "hecho",
                        "status": "reviewed",
                    }
                ],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    if human_tm:
        connection = sqlite3.connect(project / "tm.sqlite")
        connection.execute(
            "CREATE TABLE entries (src_lang TEXT NOT NULL, tgt_lang TEXT NOT NULL, "
            "source_norm TEXT NOT NULL, source TEXT NOT NULL, target TEXT NOT NULL, "
            "quality TEXT NOT NULL, created_at TEXT NOT NULL, project TEXT, length INTEGER)"
        )
        connection.execute(
            "INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            ("en", "es", "x", "x", "hecho", "human", "2026-01-01", None, 1),
        )
        connection.commit()
        connection.close()
    return project


def test_reviewed_unit_blocks_headless_reset(tmp_path: Path) -> None:
    _cli, env, calls, _tee = fake_cli_flow(tmp_path)
    project = _project_with_work(tmp_path)
    before = (project / "units.json").read_bytes()
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 8
    assert "ERROR 8" in completed.stderr
    assert "trabajo" in completed.stderr
    assert "LF_FORCE_RESET=1" in completed.stderr
    assert (project / "units.json").read_bytes() == before
    assert not list(tmp_path.glob("project.bak-*"))
    assert "init" not in calls.read_text(encoding="utf-8").split()


def test_force_reset_backs_up_reviewed_unit(tmp_path: Path) -> None:
    _cli, env, calls, _tee = fake_cli_flow(tmp_path)
    env["LF_FORCE_RESET"] = "1"
    project = _project_with_work(tmp_path)
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    backups = list(tmp_path.glob("project.bak-*"))
    assert len(backups) == 1
    backed_up = json.loads(
        (backups[0] / "units.json").read_text(encoding="utf-8")
    )
    assert backed_up["units"][0]["target"] == "hecho"
    stages = calls.read_text(encoding="utf-8").split()
    assert "init" in stages
    assert "extract" in stages


def test_empty_units_reset_without_backup(tmp_path: Path) -> None:
    _cli, env, calls, _tee = fake_cli_flow(tmp_path)
    project = tmp_path / "project"
    project.mkdir()
    (project / "linguaforge.toml").write_text(
        '[project]\nname = "vacio"\nengine = "renpy"\n'
        'source_lang = "en"\ntarget_lang = "es"\n'
        'game_path = "/tmp/vacio"\n',
        encoding="utf-8",
    )
    (project / "units.json").write_text(
        '{"schema": 1, "engine": "renpy", "units": []}\n',
        encoding="utf-8",
    )
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert not list(tmp_path.glob("project.bak-*"))
    stages = calls.read_text(encoding="utf-8").split()
    assert "init" in stages
    assert "extract" in stages


def test_human_tm_blocks_headless_reset(tmp_path: Path) -> None:
    _cli, env, calls, _tee = fake_cli_flow(tmp_path)
    project = _project_with_work(tmp_path, human_tm=True)
    tm_before = (project / "tm.sqlite").read_bytes()
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 8
    assert "ERROR 8" in completed.stderr
    assert (project / "tm.sqlite").read_bytes() == tm_before
    assert not list(tmp_path.glob("project.bak-*"))
    assert "init" not in calls.read_text(encoding="utf-8").split()


def test_interactive_reset_asks_and_backs_up_work(tmp_path: Path) -> None:
    _game, _sdk, env, log, _config = fake_zenity_flow(
        tmp_path, reset_answer=0
    )
    project = _project_with_work(tmp_path)
    completed = subprocess.run(
        [str(GUI), "--wizard"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    backups = list(tmp_path.glob("project.bak-*"))
    assert len(backups) == 1
    backed_up = json.loads(
        (backups[0] / "units.json").read_text(encoding="utf-8")
    )
    assert backed_up["units"][0]["status"] == "reviewed"
    text = log.read_text(encoding="utf-8")
    assert "trabajo" in text
    assert "Copia de seguridad" in text or "copia de seguridad" in text
    assert not (project / "units.json").exists()


def test_no_space_aborts_before_copy(tmp_path: Path) -> None:
    _cli, env, calls, _tee = fake_cli_flow(tmp_path)
    env["LF_FAKE_FREE_KB"] = "0"
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 10
    assert "ERROR 10" in completed.stderr
    assert "Espacio insuficiente" in completed.stderr
    assert "necesario" in completed.stderr
    assert "libre" in completed.stderr
    assert not (tmp_path / "copy").exists()
    stages = calls.read_text(encoding="utf-8").split()
    assert "translate" in stages
    assert "inject" not in stages


def test_space_available_completes_flow(tmp_path: Path) -> None:
    _cli, env, calls, _tee = fake_cli_flow(tmp_path)
    env["LF_FAKE_FREE_KB"] = "999999999"
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert (tmp_path / "copy" / "game").is_dir()
    stages = calls.read_text(encoding="utf-8").split()
    assert "inject" in stages


def test_headless_tolerant_flag_reaches_extract(tmp_path: Path) -> None:
    _cli, env, _calls, _tee = fake_cli_flow(tmp_path)
    args = tmp_path / "args.log"
    env["LF_TOLERANT_IMPORTS"] = "1"
    env["FAKE_ARGS"] = str(args)
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert "Extracción tolerante: puede ser parcial" in completed.stdout
    assert "--tolerant-imports" in args.read_text(encoding="utf-8")


def test_headless_passes_source_language_and_default_language(
    tmp_path: Path,
) -> None:
    _cli, env, _calls, _tee = fake_cli_flow(tmp_path)
    args = tmp_path / "args.log"
    env["LF_SRC"] = "ru"
    env["LF_TARGET"] = "es"
    env["FAKE_ARGS"] = str(args)
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    recorded = args.read_text(encoding="utf-8")
    assert "--src ru --tgt es" in recorded
    assert "--set-default-language" in recorded


def test_final_lint_module_failure_keeps_copy_with_warning(
    tmp_path: Path,
) -> None:
    _cli, env, _calls, _tee = fake_cli_flow(tmp_path, lint_mode="module")
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert "WARN No se pudo verificar la copia con el SDK" in completed.stdout
    assert completed.stdout.count("No se pudo verificar la copia con el SDK") == 1
    copy = Path(env["LF_COPY"])
    assert (copy / "jugar_es.sh").is_file()
    assert (copy / "game" / "tl" / "spanish").is_dir()


def test_final_lint_parse_failure_is_still_an_error(
    tmp_path: Path,
) -> None:
    _cli, env, _calls, _tee = fake_cli_flow(tmp_path, lint_mode="parse")
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode != 0
    assert "ERROR " in completed.stderr
    copy = Path(env["LF_COPY"])
    assert copy.is_dir()
    assert not (copy / "jugar_es.sh").exists()


def test_final_lint_base_game_parse_error_is_warning(
    tmp_path: Path,
) -> None:
    _cli, env, _calls, _tee = fake_cli_flow(
        tmp_path, lint_mode="base_parse"
    )
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert "no es compatible con la versión de Ren'Py del juego" in completed.stdout
    assert "ERROR " not in completed.stderr
    copy = Path(env["LF_COPY"])
    assert (copy / "jugar_es.sh").is_file()


def test_final_lint_prefers_game_engine_when_selected(
    tmp_path: Path,
) -> None:
    _cli, env, _calls, _tee = fake_cli_flow(tmp_path, lint_mode="parse")
    calls = tmp_path / "native_lint.log"
    launcher = tmp_path / "game" / "game.sh"
    launcher.write_text(
        "#!/bin/sh\n"
        'printf \'%s\\n\' "$*" >> "$NATIVE_LINT_CALLS"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    env["LF_GAME_ENGINE"] = "1"
    env["NATIVE_LINT_CALLS"] = str(calls)
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert "ERROR " not in completed.stderr
    recorded = calls.read_text(encoding="utf-8")
    assert str(tmp_path / "copy") in recorded
    assert "lint" in recorded
    assert (tmp_path / "copy" / "jugar_es.sh").is_file()


def test_lint_duplicate_backup_has_clear_warning(tmp_path: Path) -> None:
    _cli, env, _calls, _tee = fake_cli_flow(tmp_path, lint_mode="duplicate")
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    assert "traducciones duplicadas por respaldos" in completed.stdout
    assert (Path(env["LF_COPY"]) / "jugar_es.sh").is_file()


def test_lint_126_has_clear_message(tmp_path: Path) -> None:
    _cli, env, _calls, _tee = fake_cli_flow(tmp_path, lint_mode="126")
    completed = subprocess.run(
        [str(GUI), "--headless"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode != 0
    assert "No se pudo ejecutar un componente del SDK" in completed.stderr
