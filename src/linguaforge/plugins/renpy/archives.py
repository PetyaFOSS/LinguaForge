"""Detección de archivos `.rpa` y avisos asociados."""

from __future__ import annotations

from pathlib import Path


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
