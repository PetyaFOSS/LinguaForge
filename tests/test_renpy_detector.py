"""Detección de juegos Ren'Py."""

from __future__ import annotations

from pathlib import Path

from linguaforge.plugins.renpy.detector import RenpyDetector

DETECTOR = RenpyDetector()


def _game(tmp_path: Path) -> Path:
    game = tmp_path / "juego" / "game"
    game.mkdir(parents=True)
    return tmp_path / "juego"


def test_rpy_high_confidence(tmp_path: Path) -> None:
    root = _game(tmp_path)
    (root / "game" / "script.rpy").write_text("label start:\n    return\n")
    result = DETECTOR.detect(root)
    assert result.engine_id == "renpy"
    assert result.confidence == 0.95
    assert result.details["rpy"] == 1


def test_rpyc_high_confidence(tmp_path: Path) -> None:
    root = _game(tmp_path)
    (root / "game" / "script.rpyc").write_bytes(b"compiled")
    result = DETECTOR.detect(root / "game")
    assert result.engine_id == "renpy"
    assert result.confidence == 0.95
    assert result.details["rpyc"] == 1


def test_rpa_only(tmp_path: Path) -> None:
    root = _game(tmp_path)
    (root / "game" / "archive.rpa").write_bytes(b"archive")
    result = DETECTOR.detect(root)
    assert result.engine_id == "renpy"
    assert result.confidence == 0.6
    assert result.details["rpa"] == 1


def test_empty_game_and_missing(tmp_path: Path) -> None:
    root = _game(tmp_path)
    assert DETECTOR.detect(root).confidence == 0.0
    assert DETECTOR.detect(root).engine_id is None

    missing = tmp_path / "no-existe"
    result = DETECTOR.detect(missing)
    assert result.engine_id is None
    assert result.confidence == 0.0


def test_tl_is_ignored(tmp_path: Path) -> None:
    root = _game(tmp_path)
    tl_dir = root / "game" / "tl" / "spanish"
    tl_dir.mkdir(parents=True)
    (tl_dir / "script.rpy").write_text("translate spanish x:\n    pass\n")
    assert DETECTOR.detect(root).confidence == 0.0


def test_details_include_engine_version(tmp_path: Path) -> None:
    root = _game(tmp_path)
    (root / "game" / "script.rpy").write_text("label start:\n    return\n")
    renpy_dir = root / "renpy"
    renpy_dir.mkdir()
    (renpy_dir / "vc_version.py").write_text(
        "version = '8.5.2.26010301'\n",
        encoding="utf-8",
    )
    result = DETECTOR.detect(root)
    assert result.details["engine_version"] == "8.5.2.26010301"


def test_rpi_and_uppercase_archive_only(tmp_path: Path) -> None:
    root = _game(tmp_path)
    (root / "game" / "archive.RPI").write_bytes(b"archive")
    result = DETECTOR.detect(root)
    assert result.engine_id == "renpy"
    assert result.details["rpa"] == 1
