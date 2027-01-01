"""Lógica pura del frontal Tk: sin importar tkinter.

Este módulo Centraliza validaciones, lectura de configuración, construcción
del entorno/orden del lanzador headless y parseo de sus líneas de estado.
"""

from __future__ import annotations

import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Mapping

from linguaforge import platform as portability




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




def read_conf(path: str | Path) -> dict[str, str]:
    """Lee el formato actual `CLAVE=valor`, sin interpretar rutas."""
    result: dict[str, str] = {}
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except OSError:
        return result
    for raw in text.splitlines():
        if "=" not in raw or raw.lstrip().startswith("#"):
            continue
        key, value = raw.split("=", 1)
        key = key.strip()
        if key in {"GAME", "SDK", "PAIR", "ENGINE", "SHARED"}:
            result[key] = value.strip()
    return result


def write_conf(path: str | Path, values: Mapping[str, str]) -> None:
    """Escribe solo claves conocidas, conservando el formato histórico."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for key in ("GAME", "SDK", "PAIR", "ENGINE", "SHARED"):
        value = str(values.get(key, "")).strip()
        if value and ("\n" not in value and "\r" not in value):
            lines.append(f"{key}={value}")
    target.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")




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
    try:
        completed = subprocess.run(
            [*_script_command(script), "--list-pairs"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    if completed.returncode != 0:
        return []
    return parse_pairs(completed.stdout)


def load_engines(script: str | Path) -> list[Engine]:
    try:
        completed = subprocess.run(
            [*_script_command(script), "--list-engines"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    if completed.returncode != 0:
        return []
    return parse_engines(completed.stdout)




def build_command(script: str | Path) -> list[str]:
    """Orden sin shell para el flujo headless."""
    return [*_script_command(script), "--headless"]


def _frozen_cli_executable() -> str:
    """Ejecutable de consola emparejado con la GUI congelada."""
    candidates: list[Path] = []
    configured = os.environ.get("LF_BACKEND_EXE", "").strip()
    if configured:
        candidates.append(Path(configured))
    executable = Path(sys.executable)
    candidates.append(executable.with_name("LinguaForgeCLI.exe"))
    candidates.append(executable.with_name("LinguaForgeCLI"))
    for candidate in candidates:
        try:
            if candidate.is_file():
                return str(candidate)
        except OSError:
            continue
    return str(executable)


def cli_command(*arguments: str) -> list[str]:
    """Invoca el mismo intérprete y paquete que el resto del frontal."""
    if getattr(sys, "frozen", False):
        return [_frozen_cli_executable(), *arguments]
    return [sys.executable, "-m", "linguaforge", *arguments]


def harvest_command(
    project: str | Path,
    *,
    chain: str | None = None,
    offline: bool = False,
    opus_variant: str | None = None,
) -> list[str]:
    arguments: list[str] = ["harvest", str(project)]
    if chain:
        arguments += ["--chain", chain]
    if offline:
        arguments.append("--offline")
    if opus_variant:
        arguments += ["--opus-variant", opus_variant]
    return cli_command(*arguments)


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
    shared: bool = False,
    performance: str = "default",
    cli: str | Path | None = None,
) -> dict[str, str]:
    """Entorno del subproceso; no modifica el entorno del proceso actual."""
    env = dict(base)
    env.setdefault("PYTHONUTF8", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONUNBUFFERED", "1")
    env["LF_GAME"] = str(game)
    env["LF_SDK"] = str(sdk)
    env["LF_ENGINE"] = engine
    env["LF_SRC"] = pair.src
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
    if shared:
        env["LF_SHARED"] = "1"
    else:
        env.pop("LF_SHARED", None)
    env["LF_PERFORMANCE"] = performance or "default"
    return env



REVIEW_STATUS_FILTERS: tuple[tuple[str, str], ...] = (
    ("all", "Todas"),
    ("pending", "Pendientes"),
    ("untranslated", "Sin traducir"),
    ("mt", "Traducidas MT"),
    ("tm_fuzzy", "Sugerencia TM"),
    ("reviewed", "Revisadas"),
    ("error", "Errores"),
)

_REVIEW_STATUS_SETS: dict[str, set[str] | None] = {
    "all": None,
    "pending": {"pending"},
    "untranslated": {"pending", "error"},
    "mt": {"mt"},
    "tm_fuzzy": {"tm_fuzzy"},
    "reviewed": {"reviewed"},
    "error": {"error"},
}


def load_units_json(path: str | Path) -> list[dict[str, object]]:
    """Carga la lista de unidades de `units.json` para revisión en la GUI."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("units.json no es un objeto")
    raw = data.get("units")
    if not isinstance(raw, list):
        raise ValueError("units.json no contiene una lista 'units'")
    return [item for item in raw if isinstance(item, dict)]


def filter_review_units(
    units: list[dict[str, object]],
    query: str = "",
    status_filter: str = "all",
    limit: int = 300,
) -> tuple[list[dict[str, object]], int]:
    """Filtra unidades por texto y estado; devuelve (visibles, total)."""
    allowed = _REVIEW_STATUS_SETS.get(status_filter, None)
    terms = [term.casefold() for term in query.split() if term.strip()]
    matched: list[dict[str, object]] = []
    for unit in units:
        if allowed is not None and str(unit.get("status") or "pending") not in allowed:
            continue
        if terms:
            haystack = " ".join(
                str(unit.get(key) or "")
                for key in ("id", "source", "target", "speaker", "notes", "origin")
            ).casefold()
            if any(term not in haystack for term in terms):
                continue
        matched.append(unit)
    safe_limit = max(1, int(limit))
    return matched[:safe_limit], len(matched)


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
    if getattr(sys, "frozen", False):
        return None
    root = Path(script_dir)
    installer_sh = root / "install_models.sh"
    installer_py = root / "install_models.py"
    if (
        os.name != "nt"
        and shutil.which("bash")
        and installer_sh.is_file()
    ):
        return ["bash", str(installer_sh), "--model", model, "--yes"]
    if installer_py.is_file():
        return [sys.executable, str(installer_py), "--model", model, "--yes"]
    return None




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


def _walk_size(path: Path) -> int:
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


def _human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{int(value)} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024.0
    return f"{value:.1f} TB"


def size_for(path: str | Path) -> str:
    """Tamaño legible de una carpeta, con respaldo portable sin `du`."""
    if os.name != "nt":
        try:
            completed = subprocess.run(
                ["du", "-sh", str(path)],
                capture_output=True,
                text=True,
                check=False,
                timeout=20,
            )
        except (OSError, subprocess.TimeoutExpired):
            completed = None
        if completed is not None and completed.returncode == 0:
            text = completed.stdout.split("\t", 1)[0].strip()
            if text:
                return text
    target = Path(path)
    if not target.exists():
        return "desconocido"
    try:
        return _human_size(_walk_size(target))
    except OSError:
        return "desconocido"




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
        self._cancel_file: Path | None = None

    def _cleanup_cancel_file(self) -> None:
        if self._cancel_file is None:
            return
        try:
            self._cancel_file.unlink(missing_ok=True)
        except OSError:
            pass
        self._cancel_file = None

    def start(self) -> None:
        env = dict(self.env)
        env.setdefault("PYTHONUTF8", "1")
        env.setdefault("PYTHONIOENCODING", "utf-8")
        env.setdefault("PYTHONUNBUFFERED", "1")
        handle = tempfile.NamedTemporaryFile(
            prefix="linguaforge-cancel-", delete=False
        )
        cancel_path = Path(handle.name)
        handle.close()
        try:
            cancel_path.unlink()
        except OSError:
            pass
        self._cancel_file = cancel_path
        env["LF_CANCEL_FILE"] = str(cancel_path)
        options: dict[str, object] = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "bufsize": 1,
            "env": env,
        }
        if os.name == "nt":
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            flags |= getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
            if flags:
                options["creationflags"] = flags
        else:
            options["start_new_session"] = True
        try:
            self.process = subprocess.Popen(self.command, **options)
        except Exception:
            self._cleanup_cancel_file()
            raise
        self._thread = threading.Thread(target=self._reader, daemon=True)
        self._thread.start()

    def _reader(self) -> None:
        assert self.process is not None
        assert self.process.stdout is not None
        for line in self.process.stdout:
            self.queue.put(("line", line.rstrip("\r\n")))
        code = self.process.wait()
        self.exit_code = code
        self._cleanup_cancel_file()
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
        if self._cancel_file is not None:
            try:
                self._cancel_file.write_text("cancel\n", encoding="utf-8")
            except OSError:
                pass
            if os.name == "nt":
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
