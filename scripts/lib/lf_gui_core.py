"""Lógica pura del frontal Tk: sin importar tkinter.

Este módulo Centraliza validaciones, lectura de configuración, construcción
del entorno/orden del lanzador headless y parseo de sus líneas de estado.
"""

from __future__ import annotations

import os
import queue
import re
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping

from linguaforge import platform as portability


# ---------------------------------------------------------------- modelos


@dataclass(frozen=True, slots=True)
class Pair:
    """Par de idioma anunciado por `linguaforge_gui.sh --list-pairs`."""

    src: str
    tgt: str
    lang: str
    label: str

    @property
    def key(self) -> str:
        return f"{self.src}|{self.tgt}"


@dataclass(frozen=True, slots=True)
class Engine:
    """Motor anunciado por `linguaforge_gui.sh --list-engines`."""

    id: str
    label: str
    state: str

    @property
    def installed(self) -> bool:
        return self.state == "instalado"

    @property
    def display(self) -> str:
        return f"{self.label} - {self.state}"


@dataclass(slots=True)
class Event:
    """Una línea interpretada del lanzador headless."""

    kind: str
    line: str
    pct: int | None = None
    message: str = ""
    code: int | None = None
    log: str = ""
    data: dict[str, str] = field(default_factory=dict)


@dataclass(slots=True)
class FlowResult:
    """Resultado completo de una ejecución headless."""

    exit_code: int
    events: list[Event]
    result: dict[str, str] = field(default_factory=dict)
    error: Event | None = None
    log: str = ""


# ------------------------------------------------------------- validación


def is_game_folder(path: str | Path) -> bool:
    """La carpeta contiene `game/` (no hace falta que sea el juego aún)."""
    try:
        candidate = Path(path).expanduser()
    except (TypeError, ValueError):
        return False
    return candidate.is_dir() and (candidate / "game").is_dir()


def is_sdk_folder(path: str | Path) -> bool:
    """La carpeta contiene un `renpy.sh` ejecutable."""
    try:
        candidate = Path(path).expanduser()
    except (TypeError, ValueError):
        return False
    if not candidate.is_dir():
        return False
    for name in ("renpy.sh", "renpy.exe", "renpy.py"):
        launcher = candidate / name
        if launcher.is_file() and (
            name != "renpy.sh" or os.access(launcher, os.X_OK)
        ):
            return True
    return False


def safe_name(name: str) -> str:
    """Equivalente básico del `tr -cs '[:alnum:]_-' '_'` del lanzador."""
    return re.sub(r"[^A-Za-z0-9_-]+", "_", name)


def default_paths(game: str | Path) -> tuple[Path, Path]:
    """Rutas de copia y proyecto que usa el lanzador si no se le pasan."""
    root = Path(game).expanduser()
    base = safe_name(root.name)
    copy = root.parent / f"{base}_linguaforge_es"
    project = portability.projects_dir() / f"linguaforge_{base}"
    return copy, project


# --------------------------------------------------------------- configuración


def read_conf(path: str | Path) -> dict[str, str]:
    """Lee el formato actual `CLAVE=valor`, sin interpretar rutas."""
    result: dict[str, str] = {}
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return result
    for raw in text.splitlines():
        if "=" not in raw or raw.lstrip().startswith("#"):
            continue
        key, value = raw.split("=", 1)
        key = key.strip()
        if key in {"GAME", "SDK", "PAIR", "ENGINE"}:
            result[key] = value.strip()
    return result


def write_conf(path: str | Path, values: Mapping[str, str]) -> None:
    """Escribe solo claves conocidas, conservando el formato histórico."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for key in ("GAME", "SDK", "PAIR", "ENGINE"):
        value = str(values.get(key, "")).strip()
        if value and ("\n" not in value and "\r" not in value):
            lines.append(f"{key}={value}")
    target.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


# ------------------------------------------------------------------- listas


def parse_pairs(text: str) -> list[Pair]:
    pairs: list[Pair] = []
    for raw in text.splitlines():
        parts = raw.strip().split("|", 3)
        if len(parts) != 4:
            continue
        src, tgt, lang, label = parts
        if src and tgt and lang and label:
            pairs.append(Pair(src, tgt, lang, label))
    return pairs


def parse_engines(text: str) -> list[Engine]:
    engines: list[Engine] = []
    for raw in text.splitlines():
        parts = raw.strip().split("|", 2)
        if len(parts) != 3:
            continue
        engine_id, label, state = parts
        if engine_id and label and state:
            engines.append(Engine(engine_id, label, state))
    return engines


def _script_command(script: str | Path) -> list[str]:
    if Path(script).suffix.lower() in {".py", ".pyw"}:
        if getattr(sys, "frozen", False):
            backend = os.environ.get("LF_BACKEND_EXE", "").strip()
            return [backend or sys.executable, "--backend", str(script)]
        return [sys.executable, str(script)]
    return ["bash", str(script)]


def load_pairs(script: str | Path) -> list[Pair]:
    completed = subprocess.run(
        [*_script_command(script), "--list-pairs"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return parse_pairs(completed.stdout)


def load_engines(script: str | Path) -> list[Engine]:
    completed = subprocess.run(
        [*_script_command(script), "--list-engines"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return parse_engines(completed.stdout)


# --------------------------------------------------------------- comandos


def build_command(script: str | Path) -> list[str]:
    """Orden sin shell para el flujo headless."""
    return [*_script_command(script), "--headless"]


def cli_command(*arguments: str) -> list[str]:
    """Invoca el mismo intérprete y paquete que el resto del frontal."""
    return [sys.executable, "-m", "linguaforge", *arguments]


def harvest_command(project: str | Path) -> list[str]:
    return cli_command("harvest", str(project))


def inject_command(project: str | Path, copy: str | Path) -> list[str]:
    return cli_command(
        "inject",
        "--project",
        str(project),
        "--game-path",
        str(copy),
        "--overwrite",
    )


def build_env(
    base: Mapping[str, str],
    *,
    game: str | Path,
    sdk: str | Path,
    engine: str,
    pair: Pair,
    project: str | Path | None = None,
    copy: str | Path | None = None,
    force_reset: bool = False,
    game_engine: bool = False,
    tolerant: bool = False,
    capture: bool = False,
    images: bool = False,
    performance: str = "default",
    cli: str | Path | None = None,
) -> dict[str, str]:
    """Entorno del subproceso; no modifica el entorno del proceso actual."""
    env = dict(base)
    env["LF_GAME"] = str(game)
    env["LF_SDK"] = str(sdk)
    env["LF_ENGINE"] = engine
    env["LF_TARGET"] = pair.tgt
    if project is not None:
        env["LF_PROJECT"] = str(project)
    if copy is not None:
        env["LF_COPY"] = str(copy)
    if cli is not None:
        env["LF_CLI"] = str(cli)
    if force_reset:
        env["LF_FORCE_RESET"] = "1"
    else:
        env.pop("LF_FORCE_RESET", None)
    if game_engine:
        env["LF_GAME_ENGINE"] = "1"
    else:
        env.pop("LF_GAME_ENGINE", None)
    if tolerant:
        env["LF_TOLERANT_IMPORTS"] = "1"
    else:
        env.pop("LF_TOLERANT_IMPORTS", None)
    if capture:
        env["LF_CAPTURE"] = "1"
    else:
        env.pop("LF_CAPTURE", None)
    if images:
        env["LF_IMAGES"] = "1"
    else:
        env.pop("LF_IMAGES", None)
    env["LF_PERFORMANCE"] = performance or "default"
    return env


def tolerant_applicable(reason: str, lines: object = ()) -> bool:
    """True si el fallo parece de módulos propios y la tolerante puede ayudar."""
    parts = [reason or ""]
    if isinstance(lines, (list, tuple)):
        parts.extend(str(line) for line in lines)
    text = "\n".join(parts).lower()
    return "módulos propios" in text or "no module named" in text


def should_offer_tolerant(
    code: int, attempted: bool, reason: str, lines: object = ()
) -> bool:
    """Solo tras código 9, con módulos propios y sin haberlo intentado ya."""
    return code == 9 and not attempted and tolerant_applicable(reason, lines)


_TOLERANT_MARKERS = (
    "módulos de relleno instalados:",
    "módulos sustituidos:",
    "import ausente tolerado:",
)


def parse_tolerant_modules(line: str) -> list[str]:
    """Nombres de módulos anunciados por el extractor tolerante."""
    modules: list[str] = []
    for marker in _TOLERANT_MARKERS:
        if marker not in line:
            continue
        tail = line.split(marker, 1)[1]
        for module in tail.split(","):
            name = module.strip()
            if name and name not in modules:
                modules.append(name)
    return modules


def install_command(script_dir: str | Path, engine_id: str) -> list[str] | None:
    """Orden de instalación para los modelos OPUS-MT, si aplica."""
    if engine_id == "opus_base":
        model = "base"
    elif engine_id == "opus_big":
        model = "big"
    else:
        return None
    installer = Path(script_dir) / "install_models.sh"
    return ["bash", str(installer), "--model", model, "--yes"]


# --------------------------------------------------------------- estado


def parse_event(line: str) -> Event:
    text = line.rstrip("\r\n")
    progress = re.match(r"^PROGRESS\s+(\d{1,3})\s+(.*)$", text)
    if progress is not None:
        pct = max(0, min(100, int(progress.group(1))))
        return Event("progress", text, pct=pct, message=progress.group(2))
    result = re.match(
        r"^RESULT game=(.*?) copy=(.*?) project=(.*?) wrapper=(.*)$", text
    )
    if result is not None:
        return Event(
            "result",
            text,
            data={
                "game": result.group(1),
                "copy": result.group(2),
                "project": result.group(3),
                "wrapper": result.group(4),
            },
        )
    error = re.match(r"^ERROR\s+(\d+)\s+(.*)$", text)
    if error is not None:
        return Event(
            "error", text, code=int(error.group(1)), message=error.group(2)
        )
    warning = re.match(r"^WARN (.*)$", text)
    if warning is not None:
        return Event("warning", text, message=warning.group(1))
    log = re.match(r"^LOG\s+(.+)$", text)
    if log is not None:
        return Event("log", text, log=log.group(1))
    return Event("line", text)


def exit_message(code: int) -> str:
    messages = {
        0: "Éxito",
        1: "Error general",
        2: "Uso o argumentos inválidos",
        3: "SDK no encontrado",
        4: "Motor no reconocido",
        5: "Proveedor no disponible",
        6: "Placeholders o inyección inválidos",
        7: "El extractor no obtuvo unidades",
        8: "Reinicio bloqueado: hay trabajo sin respaldar",
        9: "Juego no compatible",
        10: "Espacio insuficiente",
        130: "Cancelado por el usuario",
    }
    return messages.get(code, f"Error desconocido ({code})")


_SDK_LINE_RE = re.compile(
    r"(?i)(error|exception|no module named|modulenotfounderror|traceback)"
    r"|\.(py|rpy)(?::\d+)?|line\s+\d+"
)


def filter_sdk_lines(text: str, limit: int = 20) -> list[str]:
    """Conserva solo líneas técnicas del SDK, sin contenido del juego."""
    selected: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or len(line) > 500:
            continue
        if _SDK_LINE_RE.search(line):
            selected.append(line)
    unique: list[str] = []
    for line in selected:
        if re.search(r"full traceback", line, re.IGNORECASE):
            continue
        if line not in unique:
            unique.append(line)
    return unique[-limit:]


def sdk_module_name(lines: Iterable[str]) -> str | None:
    for line in lines:
        match = re.search(r"No module named\s+['\"]?([A-Za-z0-9_.]+)", line)
        if match is not None:
            return match.group(1)
    return None


def sdk_failure_message(lines: Iterable[str]) -> str:
    """Mensaje en español para un fallo de carga del SDK."""
    module = sdk_module_name(lines)
    if module:
        return (
            "El SDK no pudo cargar este juego: usa módulos propios "
            f"({module}). Este juego no es compatible con esta versión."
        )
    return ""


def parse_eta_seconds(message: str) -> int | None:
    match = re.search(r"quedan\s+~?(\d{2}):(\d{2})", message)
    if match is None:
        return None
    return int(match.group(1)) * 60 + int(match.group(2))


def format_eta(seconds: int | float | None) -> str:
    if seconds is None or seconds < 0:
        return "--:--"
    total = int(seconds)
    return f"{total // 60:02d}:{total % 60:02d}"


class EtaTracker:
    """ETA simple por velocidad media de porcentaje."""

    def __init__(self) -> None:
        self.start = time.monotonic()
        self.last_time = self.start
        self.last_pct = 0
        self.last_eta = "--:--"

    def update(self, pct: int) -> str:
        now = time.monotonic()
        if pct > self.last_pct and now > self.start:
            elapsed = now - self.start
            rate = pct / elapsed if elapsed > 0 else 0
            if rate > 0:
                remaining = (100 - pct) / rate
                self.last_pct = pct
                self.last_time = now
                self.last_eta = format_eta(remaining)
                return self.last_eta
        self.last_time = now
        return self.last_eta


def size_for(path: str | Path) -> str:
    """Tamaño legible con `du -sh` (sin shell)."""
    try:
        completed = subprocess.run(
            ["du", "-sh", str(path)],
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "desconocido"
    if completed.returncode != 0:
        return "desconocido"
    return completed.stdout.split("\t", 1)[0].strip() or "desconocido"


# --------------------------------------------------------------- ejecución


class HeadlessRunner:
    """Lanza el lanzador headless y entrega sus líneas por una cola."""

    def __init__(
        self,
        script: str | Path,
        env: Mapping[str, str],
        command: Iterable[str] | None = None,
    ) -> None:
        self.script = str(script)
        self.env = dict(env)
        self.command = list(command) if command is not None else build_command(script)
        self.queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self.process: subprocess.Popen[str] | None = None
        self._thread: threading.Thread | None = None
        self.exit_code: int | None = None

    def start(self) -> None:
        self.process = subprocess.Popen(
            self.command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            start_new_session=True,
            env=self.env,
        )
        self._thread = threading.Thread(target=self._reader, daemon=True)
        self._thread.start()

    def _reader(self) -> None:
        assert self.process is not None
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self.queue.put(("line", line.rstrip("\r\n")))
        code = self.process.wait()
        self.exit_code = code
        self.queue.put(("exit", code))

    def poll(self) -> list[tuple[str, object]]:
        items: list[tuple[str, object]] = []
        while True:
            try:
                items.append(self.queue.get_nowait())
            except queue.Empty:
                break
        return items

    def cancel(self) -> None:
        if self.process is None or self.process.poll() is not None:
            return
        portability.cancel_process(self.process)

    def wait(self, timeout: float | None = None) -> int | None:
        if self.process is None:
            return None
        try:
            self.exit_code = self.process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            return None
        if self._thread is not None:
            self._thread.join(timeout=2)
        return self.exit_code


def run_flow(
    script: str | Path,
    env: Mapping[str, str],
    *,
    timeout: float = 1800,
    interrupt: Callable[["HeadlessRunner"], None] | None = None,
) -> FlowResult:
    """Ejecuta el flujo sin Tk y devuelve eventos y código real.

    `interrupt` se llama con el `HeadlessRunner` cuando llega el primer
    PROGRESS; los tests lo usan para simular cancelación.
    """
    runner = HeadlessRunner(script, env)
    runner.start()
    events: list[Event] = []
    result: dict[str, str] = {}
    error: Event | None = None
    log = ""
    deadline = time.monotonic() + timeout
    interrupted = False
    while time.monotonic() < deadline:
        for kind, payload in runner.poll():
            if kind == "exit":
                break
            event = parse_event(str(payload))
            events.append(event)
            if event.kind == "result":
                result = event.data
            elif event.kind == "error":
                error = event
            elif event.kind == "log":
                log = event.log
            elif event.kind == "progress" and interrupt is not None and not interrupted:
                interrupted = True
                interrupt(runner)
        if runner.exit_code is not None:
            break
        time.sleep(0.05)
    code = runner.wait(timeout=5)
    if code is None:
        runner.cancel()
        code = runner.wait(timeout=5)
    # Vaciar lo que haya quedado tras el exit.
    for kind, payload in runner.poll():
        if kind == "line":
            event = parse_event(str(payload))
            events.append(event)
            if event.kind == "result":
                result = event.data
            elif event.kind == "error":
                error = event
            elif event.kind == "log":
                log = event.log
    return FlowResult(
        exit_code=int(code if code is not None else -1),
        events=events,
        result=result,
        error=error,
        log=log,
    )
