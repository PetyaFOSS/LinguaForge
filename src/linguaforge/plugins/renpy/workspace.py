"""Copias de trabajo del juego para no modificar nunca el original."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from linguaforge import platform as portability

_SCRIPT_SUFFIXES = {
    ".rpy",
    ".rpyc",
    ".rpym",
    ".rpymc",
    ".rpa",
    ".rpi",
    ".py",
    ".pyc",
    ".pyo",
}

_DATA_SUFFIXES = {
    ".txt",
    ".json",
    ".csv",
    ".tsv",
    ".ini",
    ".dat",
    ".xml",
    ".yaml",
    ".yml",
    ".cfg",
    ".conf",
    ".po",
    ".poem",
    ".strings",
    ".lang",
    ".properties",
}


def _source_game_dir(game_root: Path) -> Path:
    if (game_root / "game").is_dir():
        return game_root / "game"
    if game_root.name == "game" and game_root.is_dir():
        return game_root
    raise FileNotFoundError(f"No existe game/ en {game_root}")


def _copy_regular_file(source: Path, destination: Path, link_threshold: int) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if (
        portability.can_use_symlinks()
        and source.stat().st_size >= link_threshold
    ):
        try:
            os.symlink(source, destination)
            return
        except OSError:
            pass
    shutil.copy2(source, destination)


def build_game_copy(
    game_root: Path | str,
    dest: Path | str,
    mode: str = "scripts",
    link_threshold: int = 50_000_000,
) -> Path:
    """Crea `dest/game` sin tocar el juego original.

    En modo `scripts` copia guiones, paquetes y el `tl/` existente. Los
    archivos regulares grandes se enlazan con symlink cuando es posible;
    los directorios nunca se enlazan.
    """
    if mode not in {"scripts", "full"}:
        raise ValueError("mode debe ser 'scripts' o 'full'")

    source_game = _source_game_dir(Path(game_root))
    destination_game = Path(dest) / "game"
    if destination_game.exists():
        shutil.rmtree(destination_game)
    destination_game.mkdir(parents=True)

    # Archivos RPA detectados (incluidas variantes con extensión rara) se
    # conservan en la copia de scripts; el SDK los ignora si no los reconoce.
    extra_archives: set[Path] = set()
    try:
        from linguaforge.plugins.renpy.archives import find_archives

        for archive in find_archives(source_game):
            try:
                extra_archives.add(archive.relative_to(source_game))
            except ValueError:
                continue
    except Exception:
        extra_archives = set()

    for source in source_game.rglob("*"):
        relative = source.relative_to(source_game)
        destination = destination_game / relative
        if source.is_dir() and not source.is_symlink():
            destination.mkdir(parents=True, exist_ok=True)
            continue
        if not source.is_file():
            continue

        if mode == "full":
            include = True
        else:
            in_tl = "tl" in relative.parts[:-1]
            include = (
                in_tl
                or relative in extra_archives
                or source.suffix.lower() in _SCRIPT_SUFFIXES
                or source.suffix.lower() in _DATA_SUFFIXES
            )

        if include:
            _copy_regular_file(source, destination, link_threshold)

    return destination_game
