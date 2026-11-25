"""Detección de juegos del motor Ren'Py."""

from __future__ import annotations

from pathlib import Path

from linguaforge.core.models import DetectionResult
from linguaforge.plugins.renpy.sdk import detect_game_engine_version


def _game_dir(path: Path) -> Path | None:
    if (path / "game").is_dir():
        return path / "game"
    if path.name == "game" and path.is_dir():
        return path
    return None


def _count_scripts(game_dir: Path, suffixes: tuple[str, ...]) -> int:
    count = 0
    for candidate in game_dir.rglob("*"):
        if not candidate.is_file() or candidate.suffix.lower() not in suffixes:
            continue
        relative = candidate.relative_to(game_dir)
        if "tl" in relative.parts[:-1]:
            continue
        count += 1
    return count


class RenpyDetector:
    """Detector sin estado para el plugin."""

    def detect(self, path: Path | str) -> DetectionResult:
        root = Path(path)
        game_dir = _game_dir(root)
        if game_dir is None:
            return DetectionResult(engine_id=None, confidence=0.0)

        rpy = _count_scripts(game_dir, (".rpy",))
        rpyc = _count_scripts(game_dir, (".rpyc",))
        rpa = sum(
            1
            for candidate in game_dir.rglob("*.rpa")
            if candidate.is_file()
        )

        engine_root = root if root.name != "game" else root.parent
        engine_version = detect_game_engine_version(engine_root)
        details = {
            "rpy": rpy,
            "rpyc": rpyc,
            "rpa": rpa,
            "engine_version": (
                ".".join(str(part) for part in engine_version)
                if engine_version is not None
                else None
            ),
        }

        if rpy or rpyc:
            confidence = 0.95
        elif rpa:
            confidence = 0.6
        else:
            confidence = 0.0

        return DetectionResult(
            engine_id="renpy" if confidence > 0 else None,
            confidence=confidence,
            details=details,
        )
