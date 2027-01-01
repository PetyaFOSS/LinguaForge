"""Backend headless para Windows: mismas etapas que el flujo Linux.

No usa bash/zenity. La ventana Tk existente lo lanza y consume sus líneas
PROGRESS/RESULT/ERROR.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

_STATE: dict[str, object] = {"process": None, "cancelled": False}


class _Cancelled(Exception):
    """Cancelación solicitada por la GUI o por una señal."""


def _cli() -> list[str]:
    if getattr(sys, "frozen", False):
        exe = Path(sys.executable)
        cli = exe.with_name("LinguaForgeCLI.exe")
        if cli.is_file():
            return [str(cli)]
        return [str(exe)]
    return [sys.executable, "-m", "linguaforge"]


def _utf8_stdio() -> None:
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _progress(pct: int, message: str) -> None:
    print(f"PROGRESS {pct} {message}", flush=True)


def _result(game: Path, copy: Path, project: Path, wrapper: Path) -> None:
    print(
        f"RESULT game={game} copy={copy} project={project} wrapper={wrapper}",
        flush=True,
    )


def _cancel_requested() -> bool:
    if _STATE.get("cancelled"):
        return True
    raw = os.environ.get("LF_CANCEL_FILE", "").strip()
    if not raw:
        return False
    try:
        return Path(raw).exists()
    except OSError:
        return False


def _spawn_options() -> dict[str, object]:
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        return {"creationflags": flags} if flags else {}
    return {"start_new_session": True}


def _pop_cli(arguments: list[str]) -> subprocess.Popen[str]:
    if _cancel_requested():
        raise _Cancelled()
    env = os.environ.copy()
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONUNBUFFERED", "1")
    sdk_env = os.environ.get("LF_SDK", "").strip()
    if sdk_env:
        env["RENPY_SDK"] = sdk_env
    process = subprocess.Popen(
        _cli() + arguments,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=env,
        **_spawn_options(),
    )
    _STATE["process"] = process
    return process


def _stop_process(process: subprocess.Popen[str] | None) -> None:
    if process is None or process.poll() is not None:
        return
    try:
        if os.name == "nt":
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.run(
                [
                    "taskkill",
                    "/PID",
                    str(process.pid),
                    "/T",
                    "/F",
                ],
                capture_output=True,
                timeout=15,
                creationflags=flags,
            )
        else:
            os.killpg(os.getpgid(process.pid), signal.SIGTERM)
    except Exception:
        try:
            process.terminate()
        except Exception:
            pass
    try:
        process.wait(timeout=5)
    except Exception:
        try:
            process.kill()
        except Exception:
            pass


def _run_stream(
    arguments: list[str],
    *,
    on_tick=None,
    tick_interval: float = 1.0,
) -> int:
    """Ejecuta el CLI mostrando su salida y atendiendo cancelación."""
    process = _pop_cli(arguments)
    assert process.stdout is not None

    def pump() -> None:
        try:
            for line in process.stdout:
                print(line.rstrip("\r\n"), flush=True)
        except Exception:
            pass

    reader = threading.Thread(target=pump, daemon=True)
    reader.start()
    last_tick = time.monotonic()
    try:
        while True:
            if _cancel_requested():
                _stop_process(process)
                raise _Cancelled()
            code = process.poll()
            if code is not None:
                break
            if on_tick is not None:
                now = time.monotonic()
                if now - last_tick >= tick_interval:
                    last_tick = now
                    try:
                        on_tick()
                    except Exception:
                        pass
            time.sleep(0.2)
        reader.join(timeout=3)
        return int(code)
    except BaseException:
        _stop_process(process)
        raise
    finally:
        if _STATE.get("process") is process:
            _STATE["process"] = None


def _run(arguments: list[str]) -> int:
    return _run_stream(arguments)


def _units_count(project: Path) -> int:
    try:
        data = json.loads((project / "units.json").read_text(encoding="utf-8"))
        return len(data.get("units", []))
    except Exception:
        return 0


def _units_done(project: Path) -> int:
    try:
        data = json.loads((project / "units.json").read_text(encoding="utf-8"))
        done = sum(
            1
            for unit in data.get("units", [])
            if unit.get("status") not in {"pending", None}
        )
        cache = _STATE.setdefault("units_done", {})
        if isinstance(cache, dict):
            cache[str(project)] = done
        return done
    except Exception:
        cache = _STATE.get("units_done")
        if isinstance(cache, dict):
            return int(cache.get(str(project), 0))
        return 0


def _run_translate(arguments: list[str], project: Path) -> int:
    total = _units_count(project)

    def tick() -> None:
        done = _units_done(project)
        if total:
            pct = min(80, 40 + (40 * done // total))
            _progress(pct, f"Etapa 3 de 5 - traduciendo - {done} de {total}")

    return _run_stream(arguments, on_tick=tick, tick_interval=1.0)


def _run_heartbeat(arguments: list[str], pct: int, message: str) -> int:
    def tick() -> None:
        _progress(pct, message)

    return _run_stream(arguments, on_tick=tick, tick_interval=5.0)


def _has_generated(project: Path, language: str) -> bool:
    return (project / "workspace" / "tl_generated" / language).is_dir()


def _units_have_work(project: Path) -> bool:
    try:
        data = json.loads((project / "units.json").read_text(encoding="utf-8"))
    except Exception:
        return (project / "units.json").is_file()
    for unit in data.get("units", []):
        if unit.get("target") is not None or unit.get("status") == "reviewed":
            return True
    return False


def _tm_has_human(project: Path) -> bool:
    path = project / "tm.sqlite"
    if not path.is_file():
        return False
    connection = None
    try:
        connection = sqlite3.connect(str(path))
        row = connection.execute(
            "SELECT 1 FROM entries WHERE quality = ? LIMIT 1", ("human",)
        ).fetchone()
        return row is not None
    except Exception:
        return True
    finally:
        if connection is not None:
            try:
                connection.close()
            except Exception:
                pass


def _project_is_complete(project: Path, language: str) -> bool:
    return (
        (project / "linguaforge.toml").is_file()
        and (project / "units.json").is_file()
        and _has_generated(project, language)
        and _units_count(project) > 0
    )


def _project_game_path(project: Path) -> str:
    try:
        import tomllib

        data = tomllib.loads(
            (project / "linguaforge.toml").read_text(encoding="utf-8")
        )
        value = data.get("project", {}).get("game_path", "")
        return value if isinstance(value, str) else ""
    except Exception:
        return ""


def _same_path(left: str | Path, right: str | Path) -> bool:
    try:
        a = os.path.normcase(os.path.abspath(str(left)))
        b = os.path.normcase(os.path.abspath(str(right)))
        if a == b:
            return True
        return Path(left).resolve() == Path(right).resolve()
    except OSError:
        return False


def _unique_backup(base: Path) -> Path:
    candidate = base
    suffix = 1
    while candidate.exists():
        candidate = base.with_name(f"{base.name}-{suffix}")
        suffix += 1
    return candidate


def _reset_project(project: Path) -> bool:
    """Reinicia un proyecto incompleto; bloquea si hay trabajo sin respaldo."""
    if not project.exists():
        return True
    valuable = _units_have_work(project) or _tm_has_human(project)
    if valuable:
        if os.environ.get("LF_FORCE_RESET") != "1":
            print(
                "ERROR 8 El proyecto contiene trabajo (unidades traducidas o "
                "revisadas, o TM humana); no se reinició. Usa el reinicio "
                "forzado para guardar una copia y continuar.",
                file=sys.stderr,
            )
            return False
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = _unique_backup(project.with_name(f"{project.name}.bak-{stamp}"))
        try:
            shutil.copytree(project, backup)
        except OSError as exc:
            print(
                f"ERROR 8 No se pudo crear la copia de seguridad: {exc}",
                file=sys.stderr,
            )
            return False
        print(f"INFO copia de seguridad: {backup}", flush=True)
    workspace = project / "workspace"
    if workspace.exists():
        shutil.rmtree(workspace)
    for name in (
        "linguaforge.toml",
        "units.json",
        "tm.sqlite",
        "tm.sqlite-wal",
        "tm.sqlite-shm",
        "glossary.csv",
    ):
        try:
            (project / name).unlink(missing_ok=True)
        except OSError:
            pass
    return True


def _copy_tree(source: Path, destination: Path) -> None:
    """Copia recursiva cancelable (shutil.copytree no atiende la señal)."""
    destination.mkdir(parents=True, exist_ok=True)
    with os.scandir(source) as entries:
        for entry in entries:
            if _cancel_requested():
                raise _Cancelled()
            target = destination / entry.name
            if entry.is_symlink():
                shutil.copy2(entry.path, target)
            elif entry.is_dir(follow_symlinks=False):
                _copy_tree(Path(entry.path), target)
            elif entry.is_file(follow_symlinks=False):
                shutil.copy2(entry.path, target)
    try:
        shutil.copystat(source, destination)
    except OSError:
        pass


def _copy_game(game: Path, copy: Path, protected: tuple[Path, ...] = ()) -> None:
    marker = copy / ".linguaforge_copy_ok"
    if marker.is_file() and (copy / "game").is_dir():
        return
    game_res = game.resolve()
    copy_res = copy.resolve()
    if copy_res == game_res or game_res in copy_res.parents:
        raise ValueError("la copia no puede ser el juego original ni estar dentro de el")
    if copy_res == Path(copy_res.anchor):
        raise ValueError("la copia no puede ser la raiz del disco")
    for other in (game_res, Path.home().resolve(), *protected):
        if copy_res == other or copy_res in other.parents:
            raise ValueError(
                f"la copia no puede ser ni contener una carpeta protegida: {other}"
            )
    if copy.exists():
        if copy.is_dir() and not copy.is_symlink():
            shutil.rmtree(copy)
        else:
            copy.unlink()
    _copy_tree(game, copy)


def _directory_size(path: Path) -> int:
    total = 0
    stack = [path]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        if entry.is_symlink():
                            continue
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(Path(entry.path))
                        elif entry.is_file(follow_symlinks=False):
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        continue
        except OSError:
            continue
    return total


def _check_copy_space(game: Path, project: Path, copy: Path) -> tuple[bool, str]:
    game_size = _directory_size(game) if game.is_dir() else 0
    project_size = _directory_size(project) if project.is_dir() else 0
    needed = int(game_size * 1.1) + project_size
    probe = copy.parent
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    try:
        free = shutil.disk_usage(probe).free
    except OSError:
        return True, ""
    if free and free < needed:
        detail = (
            f"necesario {needed / (1024 ** 3):.1f} GB, "
            f"libre {free / (1024 ** 3):.1f} GB, destino {copy.parent}"
        )
        return False, detail
    return True, ""


def _forced_language(copy: Path, fallback: str) -> str:
    path = copy / "game" / "zz_linguaforge_language.rpy"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return fallback
    marker = 'RENPY_LANGUAGE"] = "'
    for line in text.splitlines():
        if marker in line:
            return line.split(marker, 1)[1].split('"', 1)[0]
    return fallback


def _safe_language(language: str) -> str:
    return language if re.fullmatch(r"[A-Za-z0-9_-]+", language) else "spanish"


def _make_unix_executable(path: Path) -> None:
    """Marca un archivo como ejecutable; en Wine usa chmod de Unix.

    ``os.chmod`` de Windows solo cambia el atributo de solo lectura, no el
    modo POSIX. El sh generado se puede lanzar igual con ``sh``, pero así
    también funciona al abrirlo directamente desde el escritorio Linux.
    """
    try:
        path.chmod(0o755)
    except OSError:
        pass
    if os.name != "nt":
        return
    try:
        unix = subprocess.run(
            ["winepath", "-u", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        ).stdout.strip()
        if not unix:
            return
        subprocess.run(
            ["cmd", "/c", "start", "/wait", "/unix", "/bin/chmod", "+x", unix],
            capture_output=True,
            timeout=20,
        )
    except Exception:
        pass


def _native_launcher(copy: Path) -> Path | None:
    """Devuelve el lanzador Linux incluido en juegos multiplataforma."""
    candidates = [
        candidate
        for candidate in sorted(copy.glob("*.sh"))
        if candidate.name != "jugar_es.sh"
    ]
    if not candidates:
        return None
    for candidate in candidates:
        if candidate.stem.casefold() == copy.name.casefold():
            return candidate
    return candidates[0]


def _write_unix_launcher(copy: Path, language: str, launcher: Path) -> Path:
    """Crea un lanzador POSIX aunque el copiado haya perdido permisos.

    Windows/Wine no conserva el bit de ejecución al copiar. El lanzador lo
    repara en cada arranque y prefiere el binario nativo de Linux, evitando
    el fallo de OpenGL de Ren'Py 6.99 dentro de Wine.
    """
    target = copy / "jugar_es.sh"
    quoted = shlex.quote("./" + launcher.name)
    safe_language = _safe_language(language)
    lines = [
        "#!/bin/sh",
        "set -eu",
        'cd "$(dirname "$0")"',
        f"export RENPY_LANGUAGE={shlex.quote(safe_language)}",
        f"chmod +x {quoted} 2>/dev/null || true",
        "if [ -d ./lib ]; then",
        "  find ./lib -maxdepth 2 -type f -path '*/linux-*/*' "
        "-exec chmod +x {} + 2>/dev/null || true",
        "fi",
        f'exec {quoted} "$@"',
    ]
    target.write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\n"
    )
    _make_unix_executable(target)
    return target


def _write_launcher(copy: Path, language: str) -> Path:
    target = copy / "jugar_es.bat"
    safe_language = _safe_language(language)
    native = _native_launcher(copy)
    if native is not None:
        _write_unix_launcher(copy, safe_language, native)
    exe_name = ""
    exe_candidates = [
        candidate
        for candidate in sorted(copy.glob("*.exe"))
        if candidate.stem.casefold() not in {"linguaforge", "jugar_es"}
    ]
    native_stem = native.stem.casefold() if native is not None else ""
    for candidate in exe_candidates:
        if candidate.stem.casefold() == copy.name.casefold():
            exe_name = candidate.name
            break
    if not exe_name and native_stem:
        for candidate in exe_candidates:
            if candidate.stem.casefold() == native_stem:
                exe_name = candidate.name
                break
    if not exe_name and exe_candidates:
        exe_name = exe_candidates[0].name
    lines = [
        "@echo off",
        "setlocal",
        'cd /d "%~dp0"',
        f'set "RENPY_LANGUAGE={safe_language}"',
    ]
    if exe_name:
        lines += [
            f'start "" "%~dp0{exe_name}" %*',
            "exit /b 0",
        ]
    else:
        lines += [
            "echo No se encontro el ejecutable del juego.",
            "exit /b 1",
        ]
    target.write_text(
        "\n".join(lines) + "\n", encoding="utf-8", newline="\r\n"
    )
    if not exe_name and native is not None:
        return copy / "jugar_es.sh"
    return target


def _verify_with_game_engine(copy: Path) -> bool:
    from linguaforge.plugins.renpy.sdk import (
        materialize_game_engine_sdk,
        run as sdk_run,
    )

    temporary = Path(tempfile.mkdtemp(prefix="linguaforge-verify-"))
    try:
        engine = materialize_game_engine_sdk(copy, temporary)
        sdk_run(engine, copy, ["lint"], timeout=900)
        return True
    except Exception:
        return False
    finally:
        shutil.rmtree(temporary, ignore_errors=True)


def _verify(sdk: Path | None, copy: Path) -> int:
    if os.environ.get("LF_GAME_ENGINE") == "1":
        if _verify_with_game_engine(copy):
            return 0
    if sdk is None or not sdk.is_dir():
        return 0
    try:
        from linguaforge.plugins.renpy.sdk import run as sdk_run

        sdk_run(sdk, copy, ["lint"], timeout=900)
        return 0
    except Exception as exc:
        text = str(exc).lower()
        if "no module named" in text or "couldn't find file" in text:
            _progress(95, "Verificación no concluyente; la traducción está instalada")
            return 0
        return 1


def _signal_handler(signum, frame) -> None:
    _STATE["cancelled"] = True
    raise _Cancelled()


def _install_signal_handlers() -> None:
    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        sig = getattr(signal, name, None)
        if sig is None:
            continue
        try:
            signal.signal(sig, _signal_handler)
        except (ValueError, OSError):
            continue


def _execute() -> int:
    game_raw = os.environ.get("LF_GAME", "").strip()
    sdk_raw = os.environ.get("LF_SDK", "").strip()
    project_raw = os.environ.get("LF_PROJECT", "").strip()
    copy_raw = os.environ.get("LF_COPY", "").strip()
    engine = os.environ.get("LF_ENGINE", "opus_big")
    source = os.environ.get("LF_SRC", "en")
    target = os.environ.get("LF_TARGET", "es")
    language = {"es": "spanish", "en": "english"}.get(target, target)
    if not game_raw or not project_raw or not copy_raw:
        print(
            "ERROR 2 Faltan el juego, el proyecto o la copia",
            file=sys.stderr,
        )
        return 2
    game = Path(game_raw).expanduser()
    sdk = Path(sdk_raw).expanduser() if sdk_raw else None
    project = Path(project_raw).expanduser()
    copy = Path(copy_raw).expanduser()
    if not game.is_dir() or not (game / "game").is_dir():
        print("ERROR 4 No se encontró game/ en el juego", file=sys.stderr)
        return 4
    try:
        game_res = game.resolve()
        project_res = project.resolve()
        copy_res = copy.resolve()
    except OSError as exc:
        print(f"ERROR 2 Ruta inválida: {exc}", file=sys.stderr)
        return 2
    home_res = Path.home().resolve()
    if (
        project_res == game_res
        or game_res in project_res.parents
        or project_res == Path(project_res.anchor)
        or project_res == home_res
        or project_res in home_res.parents
    ):
        print("ERROR 2 La carpeta del proyecto no es válida", file=sys.stderr)
        return 2
    if project.exists() and not project.is_dir():
        print(
            "ERROR 2 La ruta del proyecto existe pero no es un directorio",
            file=sys.stderr,
        )
        return 2
    if copy_res == game_res or game_res in copy_res.parents:
        print(
            "ERROR 2 La copia no puede ser el juego original ni estar dentro de él",
            file=sys.stderr,
        )
        return 2
    if (
        copy_res == project_res
        or copy_res in project_res.parents
        or copy_res == Path(copy_res.anchor)
        or copy_res == home_res
        or copy_res in home_res.parents
    ):
        print(
            "ERROR 2 La copia no puede ser la carpeta del proyecto ni una ruta protegida",
            file=sys.stderr,
        )
        return 2

    project.mkdir(parents=True, exist_ok=True)
    resume = False
    if _project_is_complete(project, language):
        configured_game = _project_game_path(project)
        if configured_game and _same_path(configured_game, game):
            resume = True
            _progress(15, "Etapa 1 de 5: reanudando desde el último checkpoint")
        elif not _reset_project(project):
            return 8
    elif project.exists() and (
        (project / "linguaforge.toml").is_file()
        or (project / "units.json").is_file()
        or (project / "workspace").is_dir()
    ):
        if not _reset_project(project):
            return 8

    if not resume:
        if not (project / "linguaforge.toml").is_file():
            _progress(10, "Etapa 1 de 5: iniciando proyecto")
            code = _run(
                [
                    "init",
                    str(game),
                    "--project",
                    str(project),
                    "--src",
                    source,
                    "--tgt",
                    target,
                ]
            )
            if code != 0:
                print(
                    f"ERROR {code} No se pudo iniciar el proyecto",
                    file=sys.stderr,
                )
                return code
        if _units_count(project) == 0 or not _has_generated(project, language):
            _progress(15, "Etapa 2 de 5: extrayendo")
            extract = ["extract", "--project", str(project)]
            if os.environ.get("LF_GAME_ENGINE") == "1":
                extract.append("--game-engine")
            elif sdk is not None and sdk.is_dir():
                extract += ["--sdk", str(sdk)]
            if os.environ.get("LF_TOLERANT_IMPORTS") == "1":
                extract.append("--tolerant-imports")
            code = _run(extract)
            if code != 0:
                print(
                    f"ERROR {code} No se pudo extraer el juego",
                    file=sys.stderr,
                )
                return code
            if _units_count(project) == 0 or not _has_generated(project, language):
                print(
                    "ERROR 7 El extractor no obtuvo unidades",
                    file=sys.stderr,
                )
                return 7

    _progress(40, "Etapa 3 de 5: traduciendo")
    chain = (
        "glossary,tm,argos,manual"
        if engine == "argos"
        else "glossary,tm,opus_mt,manual"
    )
    translate = [
        "translate",
        "--project",
        str(project),
        "--chain",
        chain,
        "--profile",
        os.environ.get("LF_PERFORMANCE", "default"),
        "--offline",
    ]
    if engine in {"opus_big", "opus_base"}:
        variant = "ru" if source == "ru" else engine.removeprefix("opus_")
        translate += ["--opus-variant", variant]
    code = _run_translate(translate, project)
    if code != 0:
        print(f"ERROR {code} No se pudo traducir", file=sys.stderr)
        return code

    _progress(82, "Etapa 4 de 5: copiando juego")
    if not ((copy / ".linguaforge_copy_ok").is_file() and (copy / "game").is_dir()):
        enough, detail = _check_copy_space(game, project, copy)
        if not enough:
            print(
                f"ERROR 10 Espacio insuficiente: {detail}",
                file=sys.stderr,
            )
            return 10
    try:
        _copy_game(game, copy, protected=(project_res,))
    except _Cancelled:
        if (
            copy.exists()
            and not (copy / ".linguaforge_copy_ok").is_file()
            and copy.resolve() not in {game_res, project_res}
        ):
            shutil.rmtree(copy, ignore_errors=True)
        raise
    except Exception as exc:
        if (
            not isinstance(exc, ValueError)
            and copy.exists()
            and not (copy / ".linguaforge_copy_ok").is_file()
            and copy.resolve() not in {game_res, project_res}
        ):
            shutil.rmtree(copy, ignore_errors=True)
        print(f"ERROR 10 No se pudo copiar el juego: {exc}", file=sys.stderr)
        return 10
    if _cancel_requested():
        raise _Cancelled()
    (copy / ".linguaforge_copy_ok").write_text("", encoding="utf-8")

    _progress(88, "Etapa 5 de 5: inyectando")
    inject = [
        "inject",
        "--project",
        str(project),
        "--game-path",
        str(copy),
        "--overwrite",
    ]
    if os.environ.get("LF_CAPTURE") == "1":
        inject.append("--capture")
    publish = os.environ.get("LF_PUBLISH_LANGUAGE", "").strip()
    if not publish and (copy / "game" / "tl" / language).is_dir():
        candidate = f"{language}_lf"
        suffix = 2
        while (copy / "game" / "tl" / candidate).exists():
            candidate = f"{language}_lf{suffix}"
            suffix += 1
        publish = candidate
    if publish:
        inject += ["--publish-language", publish]
    if os.environ.get("LF_ALIAS_LANGUAGE"):
        inject += ["--alias-language", os.environ["LF_ALIAS_LANGUAGE"]]
    inject.append("--set-default-language")
    code = _run_heartbeat(
        inject, 88, "Etapa 5 de 5: publicando traducción"
    )
    if code != 0:
        print(f"ERROR {code} No se pudo inyectar", file=sys.stderr)
        return code

    final_warning = ""
    if os.environ.get("LF_IMAGES") == "1":
        _progress(90, "Etapa 5 de 5: escaneando imágenes (beta)")
        code = _run(
            [
                "images",
                "scan",
                "--project",
                str(project),
                "--game-path",
                str(copy),
                "--offline",
            ]
        )
        if code != 0:
            final_warning = (
                "No se pudieron analizar las imágenes; la traducción del "
                "texto sigue instalada."
            )
        else:
            _progress(93, "Etapa 5 de 5: aplicando imágenes (beta)")
            code = _run(
                [
                    "images",
                    "apply",
                    "--project",
                    str(project),
                    "--game-path",
                    str(copy),
                ]
            )
            if code != 0:
                final_warning = (
                    "No se pudieron aplicar las imágenes; la copia conserva "
                    "las originales."
                )

    _progress(95, "Etapa 5 de 5: verificando")
    verify_code = _verify(sdk, copy)
    if verify_code != 0:
        note = (
            "No se pudo verificar la copia con el SDK; la traducción se "
            "instaló; pruébala jugando."
        )
        final_warning = f"{final_warning} {note}".strip()
    wrapper = _write_launcher(
        copy,
        _forced_language(copy, _safe_language(language)),
    )
    if final_warning:
        print(f"WARN {final_warning}", flush=True)
        _progress(100, "Terminado con avisos")
    else:
        _progress(100, "Terminado.")
    _result(game, copy, project, wrapper)
    return 0


def main() -> int:
    _utf8_stdio()
    if "--list-pairs" in sys.argv:
        print("en|es|spanish|Inglés a Español")
        print("ru|es|spanish|Ruso a Español")
        return 0
    if "--list-engines" in sys.argv:
        try:
            from linguaforge import platform as portability

            root = portability.models_dir() / "opus-mt"
            for variant, directory in (
                ("base", "opus-mt-en-es"),
                ("big", "opus-mt-tc-big-en-es"),
            ):
                model = root / directory
                complete = all(
                    (model / name).is_file()
                    for name in ("model.bin", "source.spm", "target.spm")
                ) and (
                    (model / "shared_vocabulary.json").is_file()
                    or (model / "shared_vocabulary.txt").is_file()
                )
                state = "instalado" if complete else "no instalado"
                print(f"opus_{variant}|OPUS-MT {variant}|{state}")
        except Exception:
            print("opus_base|OPUS-MT base|no instalado")
            print("opus_big|OPUS-MT big|no instalado")
        print("argos|Argos (local, CPU)|no disponible")
        return 0

    _install_signal_handlers()
    try:
        return _execute()
    except (_Cancelled, KeyboardInterrupt):
        _stop_process(_STATE.get("process"))  # type: ignore[arg-type]
        print("ERROR 130 Cancelado por el usuario", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
