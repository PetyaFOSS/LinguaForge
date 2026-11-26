"""Localización y ejecución del SDK de Ren'Py."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from linguaforge.core.errors import LinguaForgeError, SdkNotFoundError

SDK_NOT_FOUND_MESSAGE = (
    "No se encontró el SDK de Ren'Py. Define RENPY_SDK o usa --sdk."
)
_LAUNCHER_NAMES = ("renpy.sh", "renpy.exe", "renpy.py")
_VERSION_RE = re.compile(r"Ren'Py\s+([0-9]+(?:\.[0-9]+)+)")
_VERSION_ASSIGNMENT = re.compile(
    r"^\s*version\s*=\s*['\"]([0-9]+(?:\.[0-9]+)+)['\"]",
    re.MULTILINE,
)


def _as_sdk_dir(path: Path) -> Path | None:
    """Normaliza una carpeta o un ejecutable a la raíz del SDK."""
    candidate = path.expanduser()
    if candidate.is_file():
        candidate = candidate.resolve().parent
    if candidate.is_dir() and any(
        (candidate / name).is_file() for name in _LAUNCHER_NAMES
    ):
        return candidate
    return None


def _read_config_sdk(config_path: Path) -> Path | None:
    try:
        data = tomllib.loads(config_path.read_text(encoding="utf-8"))
        raw = data.get("engine", {}).get("renpy", {}).get("sdk_path", "")
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    if not isinstance(raw, str) or not raw.strip():
        return None
    return Path(raw).expanduser()


def locate_sdk(
    cli_path: Path | str | None = None,
    config_path: Path | str | None = None,
) -> Path:
    """Localiza el SDK: CLI, TOML, entorno y PATH, en ese orden."""
    candidates: list[Path] = []

    if cli_path is not None:
        candidates.append(Path(cli_path))
    if config_path is not None:
        configured = _read_config_sdk(Path(config_path))
        if configured is not None:
            candidates.append(configured)

    env_path = os.environ.get("RENPY_SDK", "").strip()
    if env_path:
        candidates.append(Path(env_path))

    for executable in ("renpy.sh", "renpy.exe", "renpy"):
        found = shutil.which(executable)
        if found:
            candidates.append(Path(found))

    for candidate in candidates:
        sdk = _as_sdk_dir(candidate)
        if sdk is not None:
            return sdk
    raise SdkNotFoundError(SDK_NOT_FOUND_MESSAGE)


def _command_prefix(sdk: Path) -> list[str]:
    for name in ("renpy.sh", "renpy.exe"):
        candidate = sdk / name
        if candidate.is_file():
            return [str(candidate)]
    python_launcher = sdk / "renpy.py"
    if python_launcher.is_file():
        return [sys.executable, str(python_launcher)]
    raise SdkNotFoundError(SDK_NOT_FOUND_MESSAGE)


_OUTPUT_LINE_RE = re.compile(
    r"(?i)(error|exception|no module named|modulenotfounderror|traceback)"
    r"|\.(py|rpy)(?::\d+)?|line\s+\d+"
)


def _decode_output(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _filtered_output(
    stdout: str | bytes | None,
    stderr: str | bytes | None,
    limit: int = 20,
) -> str:
    """Últimas líneas técnicas de stdout/stderr, sin texto del juego."""
    lines: list[str] = []
    for raw in (
        _decode_output(stdout).splitlines()
        + _decode_output(stderr).splitlines()
    ):
        line = raw.strip()
        if not line or len(line) > 500:
            continue
        if _OUTPUT_LINE_RE.search(line):
            lines.append(line)
    return "\n".join(lines[-limit:])[:2000]


def _module_hint(output: str) -> str:
    match = re.search(r"No module named\s+['\"]?([A-Za-z0-9_.]+)", output)
    if match is None:
        return ""
    module = match.group(1)
    return (
        "El SDK no pudo cargar este juego: usa módulos propios "
        f"({module}). Este juego no es compatible con esta versión."
    )


def _failure_message(
    code: int,
    stdout: str | bytes | None,
    stderr: str | bytes | None,
) -> str:
    detail = _filtered_output(stdout, stderr)
    message = f"El SDK falló con código {code}."
    if detail:
        message = f"{message} {detail}"
    hint = _module_hint(detail)
    if hint:
        message = f"{message} {hint}"
    return message


def run(
    sdk: Path | str,
    basedir: Path | str,
    args: list[str] | tuple[str, ...],
    timeout: float = 900,
    env_extra: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Ejecuta el SDK con lista de argumentos y sin shell."""
    sdk_path = Path(sdk)
    command = [*_command_prefix(sdk_path), str(basedir), *args]
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)

    try:
        completed = subprocess.run(
            command,
            shell=False,
            timeout=timeout,
            capture_output=True,
            text=True,
            env=env,
        )
    except subprocess.TimeoutExpired as exc:
        detail = _filtered_output(exc.stdout, exc.stderr)
        hint = _module_hint(detail)
        message = f"El SDK superó el timeout de {timeout}s."
        if detail:
            message = f"{message} {detail}"
        if hint:
            message = f"{message} {hint}"
        raise LinguaForgeError(message.strip()) from exc

    if completed.returncode != 0:
        raise LinguaForgeError(
            _failure_message(
                completed.returncode, completed.stdout, completed.stderr
            )
        )
    return completed


def get_version(sdk: Path | str) -> tuple[int, ...] | None:
    """Obtiene la versión del SDK a partir de `--version`."""
    try:
        completed = run(sdk, Path(sdk), ["--version"], timeout=60)
    except (LinguaForgeError, OSError):
        return None
    match = _VERSION_RE.search(completed.stdout or "")
    if match is None:
        match = _VERSION_RE.search(completed.stderr or "")
    if match is None:
        return None
    return tuple(int(part) for part in match.group(1).split("."))


def detect_game_engine_version(game_root: Path | str) -> tuple[int, ...] | None:
    """Lee la versión del motor del juego sin ejecutarlo."""
    root = Path(game_root)
    for relative in ("renpy/vc_version.py", "renpy/__init__.py"):
        candidate = root / relative
        if not candidate.is_file():
            continue
        try:
            text = candidate.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        match = _VERSION_ASSIGNMENT.search(text)
        if match is not None:
            return tuple(int(part) for part in match.group(1).split("."))
    return None


def version_text(version: tuple[int, ...] | None) -> str:
    """Formatea una versión para mensajes."""
    if version is None:
        return "desconocida"
    return ".".join(str(part) for part in version)
