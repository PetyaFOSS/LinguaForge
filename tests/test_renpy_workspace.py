"""Copias de trabajo sin modificar el juego original."""

from __future__ import annotations

from pathlib import Path

from linguaforge.plugins.renpy.workspace import build_game_copy


def _tree(tmp_path: Path) -> Path:
    root = tmp_path / "juego"
    game = root / "game"
    (game / "tl" / "spanish").mkdir(parents=True)
    (game / "script.rpy").write_text("label start:\n    return\n")
    (game / "script.rpyc").write_bytes(b"compiled")
    (game / "archive.rpa").write_bytes(b"x" * 200)
    (game / "python-packages").mkdir()
    (game / "python-packages" / "singleton.py").write_text("x = 1\n")
    (game / "image.png").write_bytes(b"png")
    (game / "poemwords.txt").write_text("palabra\n", encoding="utf-8")
    (game / "settings.json").write_text("{}", encoding="utf-8")
    (game / "tl" / "spanish" / "script.rpy").write_text("translate spanish x:\n")
    return root


def test_scripts_mode_and_symlinks(tmp_path: Path, hash_tree) -> None:
    root = _tree(tmp_path)
    before = hash_tree(root / "game")
    copied = build_game_copy(root, tmp_path / "work", link_threshold=50)

    assert (copied / "script.rpy").is_file()
    assert (copied / "script.rpyc").is_file()
    assert (copied / "archive.rpa").is_file()
    assert (copied / "tl" / "spanish" / "script.rpy").is_file()
    assert (copied / "python-packages" / "singleton.py").is_file()
    assert (copied / "poemwords.txt").is_file()
    assert (copied / "settings.json").is_file()
    assert not (copied / "image.png").exists()
    assert (copied / "archive.rpa").is_symlink()
    assert not (copied / "script.rpy").is_symlink()
    assert not (copied / "tl").is_symlink()
    assert hash_tree(root / "game") == before


def test_full_mode(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    copied = build_game_copy(root, tmp_path / "work", mode="full", link_threshold=10_000)
    assert (copied / "image.png").is_file()
    assert (copied / "archive.rpa").is_file()
