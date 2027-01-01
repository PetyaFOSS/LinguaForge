"""Capa de portabilidad: rutas, temporales, ejecución y archivos.

Linux conserva las rutas y el comportamiento actual. En Windows se usa un
modo portable junto al ejecutable, con alternativa en el perfil del usuario
si esa carpeta no es escribible.
"""

from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path
from typing import Iterable

WINDOWS = os.name == "nt"
_RESERVED_WINDOWS = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}
_INVALID_WINDOWS = set('<>:"/\\|?*')


def is_windows(windows: bool | None = None) -> bool:
    return WINDOWS if windows is None else windows


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def is_wine() -> bool:
    """True si este proceso Windows se ejecuta bajo Wine.

    Wine expone ``wine_get_version`` en ``ntdll``; Windows real no. Sirve
    para preferir el lanzador nativo de Linux en juegos multiplataforma.
    """
    if not WINDOWS:
        return False
    try:
        import ctypes

        return hasattr(ctypes.WinDLL("ntdll"), "wine_get_version")
    except Exception:
        return False


def app_root() -> Path:
    """Raíz del programa: carpeta del .exe congelado o raíz del repo."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def portable_root() -> Path | None:
    """Modo portable explícito o junto al ejecutable congelado."""
    configured = os.environ.get("LINGUAFORGE_PORTABLE", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    if is_frozen():
        return app_root()
    return None


def _is_writable(directory: Path) -> bool:
    try:
        directory.mkdir(parents=True, exist_ok=True)
        probe = directory / ".linguaforge_write_test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        return True
    except OSError:
        return False


def data_root(windows: bool | None = None) -> Path:
    """Datos de la aplicación: portable si se puede, si no perfil."""
    portable = portable_root()
    if portable is not None and _is_writable(portable / "data"):
        return portable / "data"
    if is_windows(windows):
        appdata = os.environ.get("APPDATA", "").strip()
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / "LinguaForge"
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "linguaforge"


def projects_dir(windows: bool | None = None) -> Path:
    """Proyectos: portable/proyectos, o el valor histórico de Linux."""
    portable = portable_root()
    if portable is not None and _is_writable(portable / "proyectos"):
        return portable / "proyectos"
    if is_windows(windows):
        return data_root(windows) / "proyectos"
    return Path.home() / "proyectos"


def sdk_dir(windows: bool | None = None) -> Path:
    portable = portable_root()
    if portable is not None and _is_writable(portable / "sdks"):
        return portable / "sdks"
    if is_windows(windows):
        return data_root(windows) / "sdks"
    return Path.home() / "sdks"


def models_dir(windows: bool | None = None) -> Path:
    portable = portable_root()
    if portable is not None and _is_writable(portable / "models"):
        return portable / "models"
    if is_windows(windows):
        return data_root(windows) / "models"
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "linguaforge" / "models"


def cache_dir(windows: bool | None = None) -> Path:
    portable = portable_root()
    if portable is not None and _is_writable(portable / "cache"):
        return portable / "cache"
    return data_root(windows) / "cache"


def shared_dir(windows: bool | None = None) -> Path:
    """Carpeta de recursos compartidos entre proyectos (TM/glosario)."""
    return data_root(windows) / "shared"


def shared_glossary_path(windows: bool | None = None) -> Path:
    return shared_dir(windows) / "glossary.csv"


def shared_tm_path(windows: bool | None = None) -> Path:
    return shared_dir(windows) / "tm.sqlite"


def config_dir(windows: bool | None = None) -> Path:
    portable = portable_root()
    if portable is not None and _is_writable(portable / "config"):
        return portable / "config"
    if is_windows(windows):
        return data_root(windows) / "config"
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "linguaforge"


def temp_root() -> Path:
    """Raíz temporal del sistema, nunca una ruta /tmp fija."""
    return Path(tempfile.gettempdir())


def make_temp(prefix: str = "linguaforge-") -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix, dir=str(temp_root())))


def cleanup_temp(path: Path | str, prefix: str = "linguaforge-") -> bool:
    """Borra solo un temporal bajo la raíz temporal y con el prefijo dado."""
    candidate = Path(path).resolve()
    root = temp_root().resolve()
    if candidate == root or root not in candidate.parents:
        return False
    if not candidate.name.startswith(prefix):
        return False
    if not candidate.is_dir() or candidate.is_symlink():
        return False
    shutil.rmtree(candidate, ignore_errors=True)
    return not candidate.exists()


def long_path(path: Path | str, windows: bool | None = None) -> str:
    """Prefijo ``\\\\?\\`` para rutas largas de Windows; Linux no cambia."""
    text = str(path)
    if not is_windows(windows) or text.startswith("\\\\?\\"):
        return text
    if len(text) < 240:
        return text
    resolved = str(Path(text).absolute())
    return "\\\\?\\" + resolved


def path_key(path: Path | str) -> str:
    """Clave para comparar rutas en sistemas sin distinción de mayúsculas."""
    text = unicodedata.normalize("NFC", str(Path(path).resolve()))
    return os.path.normcase(text)


def invalid_filename_reason(name: str, windows: bool | None = None) -> str | None:
    """Motivo por el que un nombre no es válido, o None."""
    if not name or name in {".", ".."}:
        return "vacío o relativo"
    if is_windows(windows):
        if any(char in _INVALID_WINDOWS for char in name):
            return "carácter no permitido en Windows"
        if name.rstrip(" .") != name:
            return "punto o espacio final"
        stem = name.split(".", 1)[0].upper()
        if stem in _RESERVED_WINDOWS:
            return "nombre reservado de Windows"
    if any(ord(char) < 32 for char in name):
        return "carácter de control"
    return None


def collision_groups(paths: Iterable[Path | str]) -> list[list[Path]]:
    """Agrupa rutas que colisionan al ignorar mayúsculas."""
    groups: dict[str, list[Path]] = {}
    for raw in paths:
        path = Path(raw)
        key = path_key(path).casefold()
        groups.setdefault(key, []).append(path)
    return [items for items in groups.values() if len(items) > 1]


def atomic_replace(
    source: Path | str,
    destination: Path | str,
    *,
    retries: int = 8,
) -> None:
    """Reemplazo atómico con reintentos para bloqueos de Windows.

    No se borra el destino antes: eso amplía la ventana de carrera con
    antivirus, lectores de progreso o indexadores. Si Windows devuelve
    ``PermissionError`` (WinError 5/32), se reintenta con una espera corta.
    """
    src = Path(source)
    dst = Path(destination)
    last_error: OSError | None = None
    for attempt in range(max(1, retries)):
        try:
            os.replace(src, dst)
            return
        except OSError as exc:
            last_error = exc
            if attempt + 1 >= retries:
                break
            time.sleep(min(1.5, 0.15 * (attempt + 1)))
    assert last_error is not None
    raise last_error


def write_utf8(path: Path | str, text: str, newline: str = "\n") -> None:
    """Escribe UTF-8 explícito conservando el fin de línea pedido."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline=newline) as handle:
        handle.write(text)


def read_utf8(path: Path | str) -> str:
    return Path(path).read_text(encoding="utf-8-sig")


def console_needs_utf8(encoding: str | None = None) -> bool:
    current = encoding or getattr(sys.stdout, "encoding", None) or ""
    return "utf" not in current.lower()


def can_use_symlinks(windows: bool | None = None) -> bool:
    return not is_windows(windows)


def engine_command_prefix(sdk: Path | str, windows: bool | None = None) -> list[str]:
    """Comando para ejecutar el SDK capturando stdout/stderr.

    En Windows no se usa renpy.exe (ventana sin salida): se busca el Python
    de lib y renpy.py. En Linux se conserva renpy.sh/renpy.exe.
    """
    root = Path(sdk)
    if is_windows(windows):
        python = _windows_sdk_python(root)
        launcher = root / "renpy.py"
        if python is not None and launcher.is_file():
            return [str(python), str(launcher)]
        exe = root / "renpy.exe"
        if exe.is_file():
            return [str(exe)]
        launcher = root / "renpy.py"
        if launcher.is_file():
            return [sys.executable, str(launcher)]
    for name in ("renpy.sh", "renpy.exe"):
        candidate = root / name
        if candidate.is_file():
            return [str(candidate)]
    launcher = root / "renpy.py"
    if launcher.is_file():
        return [sys.executable, str(launcher)]
    return []


def _windows_sdk_python(root: Path) -> Path | None:
    lib = root / "lib"
    if lib.is_dir():
        for directory in sorted(lib.iterdir(), reverse=True):
            if not directory.is_dir():
                continue
            for name in ("python.exe", "pythonw.exe"):
                candidate = directory / name
                if candidate.is_file():
                    return candidate
    exe = root / "python.exe"
    return exe if exe.is_file() else None


def cancel_process(process: subprocess.Popen | None) -> None:
    """Cancela de forma equivalente en Linux y Windows (código 130)."""
    if process is None or process.poll() is not None:
        return
    try:
        if is_windows():
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(os.getpgid(process.pid), signal.SIGTERM)
    except (OSError, AttributeError, ValueError):
        try:
            process.terminate()
        except OSError:
            pass


def zenity_available() -> bool:
    return shutil.which("zenity") is not None
