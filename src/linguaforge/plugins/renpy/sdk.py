"""Localización y ejecución del SDK de Ren'Py."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from linguaforge import platform as portability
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
_VERSION_TUPLE = re.compile(
    r"^\s*version_tuple\s*=\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)",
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
    prefix = portability.engine_command_prefix(sdk)
    if prefix:
        return prefix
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


_PARSE_ERROR_RE = re.compile(
    r"(?i)(box_wrap|parse|syntaxerror|keyword argument|expected)"
)


def _missing_data_hint(output: str) -> str:
    for pattern in (
        r"Couldn't find file ['\"]([^'\"]+)",
        r"No such file or directory:?\s*['\"]?([^'\"\n]+)",
        r"FileNotFoundError:.*?['\"]([^'\"]+)",
    ):
        match = re.search(pattern, output, re.IGNORECASE)
        if match is not None:
            return (
                "El init del juego necesita un archivo de datos ausente "
                f"({match.group(1)})."
            )
    return ""


def _version_suggestion(
    detail: str,
    basedir: Path | str | None,
    sdk: Path | str | None,
) -> str:
    if not detail or _PARSE_ERROR_RE.search(detail) is None:
        return ""
    game_version = (
        detect_game_engine_version(basedir) if basedir is not None else None
    )
    if game_version is None:
        raw = os.environ.get("LINGUAFORGE_GAME_VERSION", "").strip()
        if raw:
            try:
                game_version = tuple(int(part) for part in raw.split("."))
            except ValueError:
                game_version = None
    if game_version is None or sdk is None:
        return ""
    sdk_version = get_version(sdk)
    if sdk_version is None or game_version[:2] == sdk_version[:2]:
        return ""
    series = ".".join(str(part) for part in game_version[:3])
    return (
        f"El juego usa Ren'Py {version_text(game_version)}; el SDK es "
        f"{version_text(sdk_version)}. Prueba el SDK de la serie {series}: "
        f"{sdk_download_url(game_version)}. Extrae con: "
        f"{sdk_install_command(game_version)}"
    )


def _failure_message(
    code: int,
    stdout: str | bytes | None,
    stderr: str | bytes | None,
    *,
    basedir: Path | str | None = None,
    sdk: Path | str | None = None,
    diagnose: bool = False,
) -> str:
    detail = _filtered_output(stdout, stderr)
    message = f"El SDK falló con código {code}."
    if detail:
        message = f"{message} {detail}"
    hint = _module_hint(detail)
    if hint:
        message = f"{message} {hint}"
    data_hint = _missing_data_hint(detail)
    if data_hint:
        message = f"{message} {data_hint}"
    if diagnose:
        suggestion = _version_suggestion(detail, basedir, sdk)
        if suggestion:
            message = f"{message} {suggestion}"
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
            encoding="utf-8",
            errors="replace",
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
    except OSError as exc:
        raise LinguaForgeError(
            f"No se pudo ejecutar el SDK: {exc}"
        ) from exc

    if completed.returncode != 0:
        raise LinguaForgeError(
            _failure_message(
                completed.returncode,
                completed.stdout,
                completed.stderr,
                basedir=basedir,
                sdk=sdk_path,
                diagnose=list(args) != ["--version"],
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


def _engine_roots(root: Path) -> list[Path]:
    """Raíces donde buscar renpy/: la dada y su padre si es la carpeta game/."""
    candidates = [root]
    if root.name == "game" and root.parent != root:
        candidates.append(root.parent)
    return candidates


def detect_game_engine_version(game_root: Path | str) -> tuple[int, ...] | None:
    """Lee la versión del motor del juego sin ejecutarlo."""
    root = Path(game_root)
    for engine_root in _engine_roots(root):
        for relative in ("renpy/vc_version.py", "renpy/__init__.py"):
            candidate = engine_root / relative
            if not candidate.is_file():
                continue
            try:
                text = candidate.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            match = _VERSION_ASSIGNMENT.search(text)
            if match is not None:
                return tuple(int(part) for part in match.group(1).split("."))
            match = _VERSION_TUPLE.search(text)
            if match is not None:
                return tuple(int(part) for part in match.groups())
    return None


def version_text(version: tuple[int, ...] | None) -> str:
    """Formatea una versión para mensajes."""
    if version is None:
        return "desconocida"
    return ".".join(str(part) for part in version)


def discover_sdks(
    extra_paths: tuple[Path | str, ...] | list[Path | str] = (),
) -> list[dict[str, object]]:
    """Lista SDK instalados en ~/sdks, RENPY_SDK y rutas extra."""
    candidates: list[Path] = []
    for raw in extra_paths:
        if raw:
            candidates.append(Path(raw).expanduser())
    env_path = os.environ.get("RENPY_SDK", "").strip()
    if env_path:
        candidates.append(Path(env_path).expanduser())
    sdks_dir = portability.sdk_dir()
    if sdks_dir.is_dir():
        candidates.extend(sorted(sdks_dir.glob("renpy-*-sdk")))
    found: list[dict[str, object]] = []
    seen: set[Path] = set()
    for candidate in candidates:
        sdk = _as_sdk_dir(candidate)
        if sdk is None:
            continue
        resolved = sdk.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        version = get_version(sdk)
        found.append(
            {
                "path": str(sdk),
                "version": version_text(version),
                "version_tuple": version,
            }
        )
    return sorted(found, key=lambda item: str(item["path"]))


def recommend_sdk(
    game_version: tuple[int, ...] | None,
    sdks: list[dict[str, object]],
) -> dict[str, object] | None:
    """Prefiere la misma serie mayor.menor; si no, el más cercano."""
    if not sdks:
        return None
    if game_version is not None:
        series = game_version[:2]
        exact = [
            sdk
            for sdk in sdks
            if sdk["version_tuple"] is not None
            and tuple(sdk["version_tuple"])[:2] == series
        ]
        if exact:
            chosen = exact[0]
            return {
                **chosen,
                "exact": True,
                "warning": "",
            }
        def distance(item: dict[str, object]) -> tuple[int, int, str]:
            version = item["version_tuple"]
            if version is None:
                return (999, 999, str(item["path"]))
            candidate = tuple(version)
            major = abs((candidate[0] if candidate else 0) - series[0])
            minor = abs(
                (candidate[1] if len(candidate) > 1 else 0) - series[1]
            )
            return (major, minor, str(item["path"]))

        chosen = min(sdks, key=distance)
        return {
            **chosen,
            "exact": False,
            "warning": (
                f"El juego usa Ren'Py {version_text(game_version)}; "
                f"el SDK es {chosen['version']}. Puede fallar."
            ),
        }
    chosen = sdks[0]
    return {
        **chosen,
        "exact": False,
        "warning": "No se pudo leer la versión del juego; se usa el SDK disponible.",
    }


def sdk_download_url(version: tuple[int, ...] | None) -> str:
    if version is None:
        return "https://www.renpy.org/latest.html"
    series = ".".join(str(part) for part in version[:3])
    return f"https://www.renpy.org/dl/{series}/renpy-{series}-sdk.tar.bz2"


def sdk_install_command(version: tuple[int, ...] | None) -> str:
    if version is None:
        return "descarga el SDK desde https://www.renpy.org/latest.html"
    series = ".".join(str(part) for part in version[:3])
    return f"tar xjf renpy-{series}-sdk.tar.bz2 -C ~/sdks"


def materialize_game_engine_sdk(
    game_root: Path | str,
    destination: Path | str,
) -> Path:
    """Copia el motor propio del juego y crea un `renpy.sh` ejecutable.

    Es una operación opt-in y siempre escribe en `destination`, nunca en el
    juego. Pensada para extraer con el motor que el juego incluye.
    """
    source = Path(game_root).expanduser()
    if (
        source.name == "game"
        and not (source / "renpy").is_dir()
        and (source.parent / "renpy").is_dir()
        and (source.parent / "lib").is_dir()
    ):
        source = source.parent
    target = Path(destination)
    if not (source / "renpy").is_dir() or not (source / "lib").is_dir():
        raise LinguaForgeError(
            "el juego no incluye renpy/ y lib/; no se puede usar su motor"
        )
    if portability.is_windows():
        native_python = any((source / "lib").glob("*/python.exe"))
        if not native_python and not (source / "renpy.exe").is_file():
            raise LinguaForgeError(
                "el motor del juego no incluye binarios de Windows; "
                "se usará el SDK de Ren'Py"
            )
    target.mkdir(parents=True, exist_ok=True)
    use_symlinks = portability.can_use_symlinks()
    shutil.copytree(source / "renpy", target / "renpy", symlinks=use_symlinks)
    shutil.copytree(source / "lib", target / "lib", symlinks=use_symlinks)
    launcher: Path | None = None
    windows_launcher: Path | None = None
    for candidate in sorted(source.iterdir()):
        if not candidate.is_file():
            continue
        suffix = candidate.suffix.lower()
        if suffix in {".sh", ".py", ".exe"}:
            shutil.copy2(candidate, target / candidate.name)
            if suffix == ".sh" and launcher is None:
                launcher = target / candidate.name
            elif suffix == ".exe" and windows_launcher is None:
                windows_launcher = target / candidate.name
    wrapper = target / "renpy.sh"
    if not wrapper.is_file():
        if portability.is_windows() and portability.engine_command_prefix(target):
            return target
        if launcher is not None:
            wrapper.write_text(
                "#!/bin/sh\nexec \"$(dirname \"$0\")/"
                f"{launcher.name}\" \"$@\"\n",
                encoding="utf-8",
            )
        elif windows_launcher is not None and shutil.which("wine"):
            wrapper.write_text(
                "#!/bin/sh\nexec wine \"$(dirname \"$0\")/"
                f"{windows_launcher.name}\" \"$@\"\n",
                encoding="utf-8",
            )
        elif windows_launcher is not None:
            raise LinguaForgeError(
                "el motor del juego es de Windows y no hay Wine; "
                "se usará el SDK de Ren'Py"
            )
        else:
            raise LinguaForgeError(
                "no se encontró un lanzador .sh ni .exe para el motor "
                "del juego"
            )
        wrapper.chmod(0o755)
    return target
