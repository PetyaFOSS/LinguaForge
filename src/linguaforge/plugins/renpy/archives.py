"""Detección de archivos `.rpa`/`.rpi` (y variantes) y avisos asociados."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from linguaforge.core.models import TranslationUnit
from linguaforge.plugins.renpy import rpa_extractor

PARTIAL_EXTRACTION_WARNING = (
    "Solo se extrajeron cadenas de interfaz del motor; el comando `translate` "
    "del SDK de Ren'Py solo lee scripts `.rpy` en claro y no procesa `.rpyc` "
    "ni el contenido de `.rpa`; el desempaquetado o la descompilación quedan "
    "fuera del MVP."
)

_ARCHIVE_SUFFIXES = {".rpa", ".rpi"}
# Sufijos de recursos que nunca son archivos RPA aunque se renombren.
_SKIP_SNIFF_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tga", ".psd",
    ".svg", ".ico", ".icns", ".ogg", ".mp3", ".wav", ".opus", ".flac",
    ".mp4", ".webm", ".mkv", ".avi", ".mov", ".ttf", ".otf", ".ttc",
    ".woff", ".woff2", ".rpy", ".rpyc", ".rpym", ".rpymc", ".py",
    ".pyc", ".pyo", ".pyw", ".exe", ".dll", ".so", ".dylib", ".pyd",
    ".zip", ".7z", ".rar", ".gz", ".bz2", ".xz", ".txt", ".json",
    ".csv", ".xml", ".html", ".htm", ".css", ".js", ".apk", ".plist",
}


def find_archives(game_dir: Path | str) -> list[Path]:
    """Lista archivos RPA del juego, incluidas extensiones renombradas."""
    root = Path(game_dir)
    if not root.is_dir():
        return []
    found: list[Path] = []
    for candidate in root.rglob("*"):
        try:
            if not candidate.is_file():
                continue
        except OSError:
            continue
        suffix = candidate.suffix.lower()
        if suffix in _ARCHIVE_SUFFIXES:
            found.append(candidate)
            continue
        if suffix in _SKIP_SNIFF_SUFFIXES:
            continue
        if rpa_extractor.looks_like_archive_file(candidate):
            found.append(candidate)
    return sorted(found, key=lambda path: path.as_posix().casefold())


def find_compiled_scripts(game_dir: Path | str) -> list[Path]:
    """Lista los `.rpyc`/`.rpymc` fuera de `tl/` de un directorio de juego."""
    root = Path(game_dir)
    if not root.is_dir():
        return []
    found: list[Path] = []
    for candidate in root.rglob("*"):
        try:
            if not candidate.is_file():
                continue
            if candidate.suffix.lower() not in {".rpyc", ".rpymc"}:
                continue
            relative = candidate.relative_to(root)
        except (OSError, ValueError):
            continue
        if "tl" in relative.parts[:-1]:
            continue
        found.append(candidate)
    return sorted(found, key=lambda path: path.as_posix().casefold())


def warnings_for_archives(
    game_dir: Path | str,
    generated_dir: Path | str | None = None,
) -> list[str]:
    """Avisa si hay archivos `.rpa` y el SDK no generó traducciones."""
    archives = find_archives(game_dir)
    if not archives:
        return []

    if generated_dir is not None:
        generated = Path(generated_dir)
        if generated.is_dir() and any(
            candidate.is_file() and candidate.suffix.lower() == ".rpy"
            for candidate in generated.rglob("*")
        ):
            return []

    return [
        "El juego usa archivos .rpa y el SDK no generó archivos de traducción; "
        "el contenido empaquetado puede no haberse extraído."
    ]


def partial_extraction_warnings(
    units: Sequence[TranslationUnit],
    game_dir: Path | str,
) -> list[str]:
    """Avisa si hay juego compilado y no se extrajo nada del juego.

    Se considera juego compilado si hay algún `.rpa`/`.rpi` o algún
    `.rpyc`/`.rpymc` fuera de `tl/`. El aviso también aparece cuando no hay
    unidades.
    """
    if not find_archives(game_dir) and not find_compiled_scripts(game_dir):
        return []

    script_name = Path(game_dir).name
    prefix = f"{script_name}/"
    origins = [
        (unit.origin or "").replace("\\", "/")
        for unit in units
    ]
    has_game_origin = any(origin.startswith(prefix) for origin in origins)
    if has_game_origin:
        return []
    return [PARTIAL_EXTRACTION_WARNING]
