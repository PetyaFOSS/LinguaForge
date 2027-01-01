"""Pruebas de la lógica pura y del lanzador interno del frontal Tk."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
GUI = SCRIPTS / "linguaforge_gui.sh"
TK = SCRIPTS / "lf_gui_tk.py"
sys.path.insert(0, str(SCRIPTS / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import lf_gui_core as core  # noqa: E402
import test_scripts as helpers  # noqa: E402


def test_folder_validation(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    (game / "game").mkdir(parents=True)
    assert core.is_game_folder(game) is True
    assert core.is_game_folder(tmp_path) is False
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    assert core.is_sdk_folder(sdk) is False
    launcher = sdk / "renpy.sh"
    launcher.write_text("#!/bin/sh\n", encoding="utf-8")
    launcher.chmod(0o755)
    assert core.is_sdk_folder(sdk) is True


def test_conf_roundtrip_and_format(tmp_path: Path) -> None:
    path = tmp_path / "launcher.conf"
    core.write_conf(
        path,
        {"GAME": "/a b", "SDK": "/sdk", "PAIR": "en|es", "ENGINE": "argos"},
    )
    assert path.read_text(encoding="utf-8") == (
        "GAME=/a b\nSDK=/sdk\nPAIR=en|es\nENGINE=argos\n"
    )
    values = core.read_conf(path)
    assert values["GAME"] == "/a b"
    assert values["PAIR"] == "en|es"


def test_events_and_eta() -> None:
    progress = core.parse_event(
        "PROGRESS 42 Etapa 3 de 5 - traduciendo - quedan ~01:05"
    )
    assert progress.kind == "progress"
    assert progress.pct == 42
    assert core.parse_eta_seconds(progress.message) == 65
    result = core.parse_event(
        "RESULT game=/tmp/a b copy=/tmp/c d project=/tmp/p wrapper=/tmp/w"
    )
    assert result.kind == "result"
    assert result.data["copy"] == "/tmp/c d"
    warning = core.parse_event("WARN Terminado con avisos")
    assert warning.kind == "warning"
    assert warning.message == "Terminado con avisos"
    error = core.parse_event("ERROR 8 Reinicio bloqueado")
    assert error.kind == "error"
    assert error.code == 8
    log = core.parse_event("LOG /tmp/linguaforge.log")
    assert log.log == "/tmp/linguaforge.log"
    assert core.format_eta(None) == "--:--"
    assert core.format_eta(0) == "00:00"
    assert core.format_eta(125) == "02:05"


def test_build_env_and_command(tmp_path: Path) -> None:
    pair = core.Pair("en", "es", "spanish", "Inglés a Español")
    env = core.build_env(
        {"KEEP": "1", "LF_FORCE_RESET": "1"},
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="opus_base",
        pair=pair,
        project=tmp_path / "proj",
        copy=tmp_path / "copy",
        force_reset=False,
    )
    assert env["KEEP"] == "1"
    assert env["LF_ENGINE"] == "opus_base"
    assert env["LF_SRC"] == "en"
    assert env["LF_TARGET"] == "es"
    assert "LF_FORCE_RESET" not in env
    assert "LF_GAME_ENGINE" not in env
    assert core.build_command(GUI) == ["bash", str(GUI), "--headless"]
    engine_env = core.build_env(
        {},
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="argos",
        pair=pair,
        game_engine=True,
    )
    assert engine_env["LF_GAME_ENGINE"] == "1"


def test_list_flags() -> None:
    pairs = subprocess.run(
        ["bash", str(GUI), "--list-pairs"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert pairs.stdout.strip().splitlines() == [
        "en|es|spanish|Inglés a Español",
        "ru|es|spanish|Ruso a Español",
    ]
    engines = subprocess.run(
        ["bash", str(GUI), "--list-engines"],
        capture_output=True,
        text=True,
        check=True,
    )
    lines = [line for line in engines.stdout.splitlines() if line]
    assert len(lines) == 3
    parsed = core.parse_engines(engines.stdout)
    assert {engine.id for engine in parsed} == {"argos", "opus_base", "opus_big"}
    assert all(engine.state in {"instalado", "no instalado", "no disponible"} for engine in parsed)


def test_full_flow_with_fake_sdk(tmp_path: Path) -> None:
    game = helpers.prepare_game(tmp_path)
    sdk = helpers.fake_sdk(tmp_path)
    before = helpers.tree_hash(game)
    env = helpers.gui_env(tmp_path, game, sdk)
    result = core.run_flow(GUI, env, timeout=900)
    assert result.exit_code == 0
    assert result.result["copy"] == str(tmp_path / "copy")
    assert Path(result.result["wrapper"]).is_file()
    assert (tmp_path / "copy" / "game").is_dir()
    assert helpers.tree_hash(game) == before
    assert result.error is None


def test_code_8_and_force_reset(tmp_path: Path) -> None:
    _cli, env, _calls, _tee = helpers.fake_cli_flow(tmp_path)
    helpers._project_with_work(tmp_path)
    result = core.run_flow(GUI, env, timeout=120)
    assert result.exit_code == 8
    assert result.error is not None
    assert result.error.code == 8
    assert not list(tmp_path.glob("project.bak-*"))

    forced = dict(env)
    forced["LF_FORCE_RESET"] = "1"
    result = core.run_flow(GUI, forced, timeout=120)
    assert result.exit_code == 0
    backups = list(tmp_path.glob("project.bak-*"))
    assert len(backups) == 1
    assert (backups[0] / "units.json").is_file()


def test_extract_error_has_real_code(tmp_path: Path) -> None:
    _cli, env, calls, _tee = helpers.fake_cli_flow(tmp_path, mode="fail")
    result = core.run_flow(GUI, env, timeout=120)
    assert result.exit_code == 1
    assert result.error is not None
    assert result.error.code == 1
    stages = calls.read_text(encoding="utf-8").split()
    assert "translate" not in stages
    assert "inject" not in stages


def test_cancel_and_resume_through_frontend(tmp_path: Path) -> None:
    _cli, env, calls, _tee = helpers.fake_cli_flow(tmp_path, mode="slow")
    env["FAKE_TRANSLATE_SLEEP"] = "4"
    runner = core.HeadlessRunner(GUI, env)
    runner.start()
    started = False
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        for kind, payload in runner.poll():
            if kind == "line":
                event = core.parse_event(str(payload))
                if event.kind == "progress" and (event.pct or 0) >= 40:
                    started = True
        if started:
            runner.cancel()
            break
        time.sleep(0.1)
    code = runner.wait(timeout=30)
    assert started is True
    assert code == 130

    resumed_env = dict(env)
    resumed_env["FAKE_TRANSLATE_SLEEP"] = "0"
    result = core.run_flow(GUI, resumed_env, timeout=120)
    assert result.exit_code == 0
    stages = calls.read_text(encoding="utf-8").split()
    assert stages.count("init") == 1
    assert stages.count("extract") == 1


@pytest.mark.skipif(
    shutil.which("xvfb-run") is None,
    reason="xvfb-run no instalado; no se puede probar la ventana sin pantalla",
)
def test_tk_smoke_under_xvfb() -> None:
    completed = subprocess.run(
        ["xvfb-run", "-a", sys.executable, str(TK)],
        env={**os.environ, "LF_UI_SMOKE": "1"},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0, completed.stderr


def test_sdk_module_error_is_explained_without_game_text() -> None:
    text = (
        "PROGRESS 15 Etapa 2 de 5: extrayendo\n"
        "DIALOGO PRIVADO DEL JUEGO\n"
        "Traceback (most recent call last):\n"
        '  File "game/src/+config.rpy", line 2, in <module>\n'
        "ModuleNotFoundError: No module named 'saga'\n"
    )
    lines = core.filter_sdk_lines(text)
    assert "DIALOGO PRIVADO DEL JUEGO" not in lines
    message = core.sdk_failure_message(lines)
    assert "módulos propios" in message
    assert "(saga)" in message
    assert "no es compatible" in message


def test_other_sdk_error_keeps_only_filtered_lines() -> None:
    text = (
        "TEXTO DEL JUEGO QUE NO DEBE SALIR\n"
        "Exception: fallo de prueba\n"
        "  File \"renpy/script.py\", line 1098\n"
        "warning sin interés\n"
    )
    lines = core.filter_sdk_lines(text)
    assert lines == [
        "Exception: fallo de prueba",
        'File "renpy/script.py", line 1098',
    ]
    assert core.sdk_failure_message(lines) == ""


def test_progress_is_not_duplicated_in_log(tmp_path: Path) -> None:
    game = helpers.prepare_game(tmp_path)
    sdk = helpers.fake_sdk(tmp_path)
    env = helpers.gui_env(tmp_path, game, sdk)
    result = core.run_flow(GUI, env, timeout=900)
    assert result.exit_code == 0
    logs = list((tmp_path / "project" / "logs").glob("*.log"))
    assert logs
    lines = logs[0].read_text(encoding="utf-8").splitlines()
    progress = [line for line in lines if line.startswith("PROGRESS ")]
    assert progress
    assert all(
        progress[index] != progress[index - 1]
        for index in range(1, len(progress))
    )


def test_window_labels_are_ascii_safe() -> None:
    files = [
        SCRIPTS / "linguaforge_gui.sh",
        SCRIPTS / "lf_gui_tk.py",
        SCRIPTS / "lib" / "langs.sh",
        SCRIPTS / "lib" / "lf_gui_core.py",
    ]
    for path in files:
        text = path.read_text(encoding="utf-8")
        for char in ("→", "·", "—"):
            assert char not in text, f"{char!r} en {path}"


def test_gui_reports_sdk_module_error_from_stdout(tmp_path: Path) -> None:
    game = helpers.prepare_game(tmp_path)
    sdk = tmp_path / "sdk_module"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    launcher.write_text(
        "#!/bin/sh\n"
        'if [ "$2" = "translate" ]; then\n'
        "  printf 'Full traceback:\\n'\n"
        "  printf 'Traceback (most recent call last):\\n'\n"
        '  printf \'  File "game/src/+config.rpy", line 2\\n\'\n'
        "  printf \"ModuleNotFoundError: No module named 'saga'\\n\"\n"
        "  printf 'Error: linea repetida\\n'\n"
        "  printf 'Error: linea repetida\\n'\n"
        "  printf \"ModuleNotFoundError: No module named 'saga'\\n\"\n"
        "  exit 1\n"
        "fi\n"
        'if [ "$2" = "--version" ]; then echo "Ren\'Py 8.4.1"; exit 0; fi\n'
        "exit 0\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    env = helpers.gui_env(tmp_path, game, sdk)
    result = core.run_flow(GUI, env, timeout=300)
    combined = "\n".join(event.line for event in result.events)
    assert result.exit_code == 9
    assert "Juego no compatible" in combined
    assert combined.count("El SDK no pudo cargar este juego") == 1
    assert combined.count("ModuleNotFoundError") == 1
    assert "Full traceback" not in combined
    assert "módulos propios (saga)" in combined
    assert "no es compatible" in combined
    assert combined.index("El SDK no pudo cargar") < combined.index(
        "ModuleNotFoundError"
    )
    assert not (tmp_path / "copy").exists()
    logs = list((tmp_path / "project" / "logs").glob("*.log"))
    assert logs
    log_text = logs[0].read_text(encoding="utf-8")
    assert "No module named 'saga'" in log_text
    assert "Full traceback" not in log_text
    assert "The vault door hums" not in log_text


def test_tolerant_imports_env_and_detection(tmp_path: Path) -> None:
    pair = core.Pair("en", "es", "spanish", "Inglés a Español")
    base = {"LF_TOLERANT_IMPORTS": "old"}
    off = core.build_env(
        base,
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="argos",
        pair=pair,
    )
    assert "LF_TOLERANT_IMPORTS" not in off
    on = core.build_env(
        base,
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="argos",
        pair=pair,
        tolerant=True,
    )
    assert on["LF_TOLERANT_IMPORTS"] == "1"
    assert base["LF_TOLERANT_IMPORTS"] == "old"
    captured = core.build_env(
        {},
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="argos",
        pair=pair,
        capture=True,
    )
    assert captured["LF_CAPTURE"] == "1"
    images = core.build_env(
        {},
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="argos",
        pair=pair,
        images=True,
    )
    assert images["LF_IMAGES"] == "1"
    assert "LF_CAPTURE" not in core.build_env(
        {},
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="argos",
        pair=pair,
    )
    assert "LF_IMAGES" not in core.build_env(
        {},
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="argos",
        pair=pair,
    )
    assert core.build_env(
        {},
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="argos",
        pair=pair,
    )["LF_PERFORMANCE"] == "default"
    assert core.build_env(
        {},
        game=tmp_path / "juego",
        sdk=tmp_path / "sdk",
        engine="argos",
        pair=pair,
        performance="alto",
    )["LF_PERFORMANCE"] == "alto"
    assert core.tolerant_applicable(
        "El SDK no pudo cargar este juego: usa módulos propios (saga)."
    )
    assert core.tolerant_applicable(
        "No se pudo extraer",
        ["ModuleNotFoundError: No module named 'saga'"],
    )
    assert not core.tolerant_applicable("Espacio insuficiente")
    reason = "usa módulos propios (saga)"
    assert core.should_offer_tolerant(9, False, reason)
    assert not core.should_offer_tolerant(9, True, reason)
    assert not core.should_offer_tolerant(8, False, reason)
    assert not core.should_offer_tolerant(9, False, "Espacio insuficiente")
    assert core.parse_tolerant_modules(
        "aviso: tolerant: módulos de relleno instalados: saga, saga.pref"
    ) == ["saga", "saga.pref"]
    assert core.parse_tolerant_modules(
        "aviso: import ausente tolerado: saga"
    ) == ["saga"]
    assert core.parse_tolerant_modules("aviso: otra cosa") == []


def test_shell_passes_tolerant_flag(tmp_path: Path) -> None:
    text = GUI.read_text(encoding="utf-8")
    assert "--tolerant-imports" in text
    assert "LF_TOLERANT_IMPORTS" in text
    assert "Extracción tolerante: puede ser parcial" in text
    assert "LF_CAPTURE" in text
    assert "--capture" in text


def test_gui_cli_helpers_use_module_entrypoint(tmp_path: Path) -> None:
    assert core.harvest_command(tmp_path / "proyecto") == [
        sys.executable,
        "-m",
        "linguaforge",
        "harvest",
        str(tmp_path / "proyecto"),
    ]
    assert core.inject_command(tmp_path / "proyecto", tmp_path / "copia") == [
        sys.executable,
        "-m",
        "linguaforge",
        "inject",
        "--project",
        str(tmp_path / "proyecto"),
        "--game-path",
        str(tmp_path / "copia"),
        "--overwrite",
    ]


def test_python_module_entrypoint_runs() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "linguaforge", "--help"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert completed.returncode == 0
    assert "harvest" in completed.stdout


def test_build_command_uses_python_for_py_script(tmp_path: Path) -> None:
    script = tmp_path / "backend.py"
    script.write_text("print('x')\n", encoding="utf-8")
    assert core.build_command(script) == [
        sys.executable,
        str(script),
        "--headless",
    ]


def test_load_pairs_from_python_backend(tmp_path: Path) -> None:
    script = tmp_path / "backend.py"
    script.write_text(
        "print('en|es|spanish|Inglés a Español')\n", encoding="utf-8"
    )
    pairs = core.load_pairs(script)
    assert len(pairs) == 1
    assert pairs[0].label == "Inglés a Español"


def test_cancel_delegates_to_platform(monkeypatch) -> None:
    from linguaforge import platform as portability

    calls = []
    monkeypatch.setattr(portability, "cancel_process", calls.append)
    script = Path("noexiste.sh")
    runner = core.HeadlessRunner(script, {})

    class FakeProcess:
        def poll(self):
            return None

        pid = 123

    runner.process = FakeProcess()
    runner.cancel()
    assert calls == [runner.process]


def test_cli_command_uses_frozen_console_exe(tmp_path, monkeypatch) -> None:
    cli = tmp_path / "LinguaForgeCLI.exe"
    cli.write_bytes(b"")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "LinguaForge.exe"))
    monkeypatch.setenv("LF_BACKEND_EXE", str(cli))
    assert core.cli_command("doctor") == [str(cli), "doctor"]
    assert core.harvest_command(
        tmp_path / "proyecto",
        chain="glossary,tm,opus_mt,manual",
        offline=True,
        opus_variant="big",
    ) == [
        str(cli),
        "harvest",
        str(tmp_path / "proyecto"),
        "--chain",
        "glossary,tm,opus_mt,manual",
        "--offline",
        "--opus-variant",
        "big",
    ]


def test_conf_with_utf8_bom_is_read(tmp_path) -> None:
    path = tmp_path / "launcher.conf"
    path.write_bytes(
        "\ufeffGAME=C:\\juegos\\demo\nSDK=C:\\renpy-sdk\n".encode("utf-8")
    )
    values = core.read_conf(path)
    assert values["GAME"] == "C:\\juegos\\demo"
    assert values["SDK"] == "C:\\renpy-sdk"
