"""Inyector: publicación, respaldos, dry-run y errores atómicos."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from linguaforge.core.errors import InjectionError
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.plugins.renpy.injector import inject
from linguaforge.plugins.renpy.tl_parser import parse

GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden" / "tl_spanish"


def _workspace(tmp_path: Path) -> Path:
    workspace = tmp_path / "work"
    destination = workspace / "tl_generated" / "spanish"
    shutil.copytree(GOLDEN, destination)
    return workspace


def _script_entries() -> list:
    text = (GOLDEN / "script.rpy").read_text(encoding="utf-8")
    return parse(text).entries


def _target_text(text: str, entry) -> str:
    return text[entry.target_span[0] : entry.target_span[1]][1:-1]


def _game(tmp_path: Path) -> Path:
    game = tmp_path / "juego"
    (game / "game").mkdir(parents=True)
    (game / "game" / "keep.txt").write_text("no tocar", encoding="utf-8")
    return game


def test_inject_three_units_and_keep_pending(tmp_path: Path, hash_tree) -> None:
    workspace = _workspace(tmp_path)
    entries = _script_entries()
    units = [
        TranslationUnit(
            id=entry.unit_id,
            source=entry.source,
            kind=entry.kind,
            status=UnitStatus.PENDING,
        )
        for entry in entries
    ]
    for index, target in enumerate(("Hola uno.", "Hola dos.", "Hola tres.")):
        units[index].target = target
        units[index].status = UnitStatus.REVIEWED
    game = _game(tmp_path)
    before = hash_tree(game / "game")

    report = inject(game, units, workspace)

    target_file = game / "game" / "tl" / "spanish" / "script.rpy"
    assert target_file.is_file()
    assert report.backup_path is None
    reparsed = parse(target_file.read_text(encoding="utf-8"))
    assert _target_text(
        target_file.read_text(encoding="utf-8"), reparsed.entries[0]
    ) == "Hola uno."
    assert _target_text(
        target_file.read_text(encoding="utf-8"), reparsed.entries[1]
    ) == "Hola dos."
    assert _target_text(
        target_file.read_text(encoding="utf-8"), reparsed.entries[2]
    ) == "Hola tres."
    assert _target_text(
        target_file.read_text(encoding="utf-8"), reparsed.entries[3]
    ) == ""

    after = hash_tree(game / "game")
    assert all(
        key in before or key.startswith("tl/")
        for key in after
    )
    assert before["keep.txt"] == after["keep.txt"]


def test_invalid_target_does_not_touch_game(tmp_path: Path, hash_tree) -> None:
    workspace = _workspace(tmp_path)
    entries = _script_entries()
    units = [
        TranslationUnit(id=entry.unit_id, source=entry.source, status=UnitStatus.PENDING)
        for entry in entries
    ]
    units[0].target = "\x00"
    units[0].status = UnitStatus.REVIEWED
    game = _game(tmp_path)
    before = hash_tree(game)

    with pytest.raises(InjectionError, match=entries[0].unit_id):
        inject(game, units, workspace)

    assert hash_tree(game) == before


def test_backup_and_overwrite(tmp_path: Path) -> None:
    workspace = _workspace(tmp_path)
    entries = _script_entries()
    units = [
        TranslationUnit(id=entry.unit_id, source=entry.source, status=UnitStatus.PENDING)
        for entry in entries
    ]
    units[0].target = "Hola."
    units[0].status = UnitStatus.REVIEWED
    game = _game(tmp_path)
    old_dir = game / "game" / "tl" / "spanish"
    old_dir.mkdir(parents=True)
    (old_dir / "old.txt").write_text("viejo", encoding="utf-8")

    report = inject(game, units, workspace)

    assert report.backup_path is not None
    assert report.backup_path.is_dir()
    assert report.backup_path.name.startswith("spanish.bak-")
    assert (report.backup_path / "old.txt").is_file()

    report2 = inject(game, units, workspace, {"overwrite": True})
    assert report2.backup_path is None
    assert not (game / "game" / "tl" / "spanish" / "old.txt").exists()


def test_dry_run_writes_nothing_in_game(tmp_path: Path) -> None:
    workspace = _workspace(tmp_path)
    entries = _script_entries()
    units = [
        TranslationUnit(id=entry.unit_id, source=entry.source, status=UnitStatus.PENDING)
        for entry in entries
    ]
    units[0].target = "Hola."
    units[0].status = UnitStatus.REVIEWED
    game = _game(tmp_path)

    report = inject(game, units, workspace, {"dry_run": True})

    assert report.written_files
    assert not (game / "game" / "tl").exists()


def test_rename_failure_restores_backup(tmp_path: Path, monkeypatch) -> None:
    workspace = _workspace(tmp_path)
    entries = _script_entries()
    units = [
        TranslationUnit(id=entry.unit_id, source=entry.source, status=UnitStatus.PENDING)
        for entry in entries
    ]
    units[0].target = "Hola."
    units[0].status = UnitStatus.REVIEWED
    game = _game(tmp_path)
    target_dir = game / "game" / "tl" / "spanish"
    target_dir.mkdir(parents=True)
    (target_dir / "old.txt").write_text("viejo", encoding="utf-8")

    original_rename = Path.rename

    def flaky_rename(self: Path, target: Path):
        if self.name.startswith(".spanish.tmp-") and Path(target).name == "spanish":
            raise OSError("fallo simulado")
        return original_rename(self, target)

    monkeypatch.setattr(Path, "rename", flaky_rename)
    with pytest.raises(InjectionError, match="No se pudo publicar"):
        inject(game, units, workspace)

    restored = game / "game" / "tl" / "spanish" / "old.txt"
    assert restored.is_file()
    assert restored.read_text(encoding="utf-8") == "viejo"


def test_set_default_language(tmp_path: Path) -> None:
    workspace = _workspace(tmp_path)
    entries = _script_entries()
    units = [
        TranslationUnit(id=entry.unit_id, source=entry.source, status=UnitStatus.PENDING)
        for entry in entries
    ]
    units[0].target = "Hola."
    units[0].status = UnitStatus.REVIEWED
    game = _game(tmp_path)

    inject(game, units, workspace, {"set_default_language": True})

    config = game / "game" / "tl" / "spanish" / "zz_linguaforge_lang.rpy"
    assert config.is_file()
    assert 'config.default_language = "spanish"' in config.read_text(
        encoding="utf-8"
    )
