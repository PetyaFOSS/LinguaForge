"""Detección de archivos `.rpa` y avisos asociados."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from linguaforge.core.models import TranslationUnit

PARTIAL_EXTRACTION_WARNING = (
    "Solo se extrajeron cadenas de interfaz del motor; el comando `translate` "
    "del SDK de Ren'Py solo lee scripts `.rpy` en claro y no procesa `.rpyc` "
    "ni el contenido de `.rpa`; el desempaquetado o la descompilación quedan "
    "fuera del MVP."
)


def find_archives(game_dir: Path | str) -> list[Path]:
    """Lista los archivos `.rpa` de un directorio de juego."""
    root = Path(game_dir)
    if not root.is_dir():
        return []
    return sorted(
        candidate
        for candidate in root.rglob("*.rpa")
        if candidate.is_file()
    )


def find_compiled_scripts(game_dir: Path | str) -> list[Path]:
    """Lista los `.rpyc` fuera de `tl/` de un directorio de juego."""
    root = Path(game_dir)
    if not root.is_dir():
        return []
    return sorted(
        candidate
        for candidate in root.rglob("*.rpyc")
        if candidate.is_file()
        and "tl" not in candidate.relative_to(root).parts[:-1]
    )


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

    Se considera juego compilado si hay algún `.rpa` o algún `.rpyc` fuera de
    `tl/`. El aviso también aparece cuando no hay unidades.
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
