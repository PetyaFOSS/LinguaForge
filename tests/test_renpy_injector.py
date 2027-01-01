"""Inyector: publicación, respaldos, dry-run y errores atómicos."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

from linguaforge.core.errors import InjectionError
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.plugins.renpy.injector import inject
from linguaforge.plugins.renpy.tl_parser import parse

GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden" / "tl_spanish"
SAMPLE = Path(__file__).resolve().parent / "fixtures" / "renpy_sample_game"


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
    assert "game" not in report.backup_path.parts
    assert (report.backup_path / ".linguaforge_backup").is_file()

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
    text = config.read_text(encoding="utf-8")
    assert 'config.default_language = "spanish"' in text
    assert 'define config.language = "spanish"' in text
    assert "os.environ[\"RENPY_LANGUAGE\"] = \"spanish\"" in text
    assert "_lf_language_guard" in text
    assert "renpy.change_language" in text


def _duplicate_workspace(
    tmp_path: Path, *, with_dialogue: bool = False
) -> tuple[Path, list[TranslationUnit]]:
    workspace = tmp_path / "work"
    generated = workspace / "tl_generated" / "spanish"
    generated.mkdir(parents=True)
    dialogue = ""
    if with_dialogue:
        dialogue = (
            "translate spanish start:\n"
            "\n"
            '    # e "Hello"\n'
            '    e ""\n'
            "\n"
        )
    strings = (
        "translate spanish strings:\n"
        "\n"
        '    old "Same"\n'
        '    new ""\n'
        "\n"
        '    old "Other"\n'
        '    new ""\n'
    )
    (generated / "a.rpy").write_text(dialogue + strings, encoding="utf-8")
    (generated / "b.rpy").write_text(strings, encoding="utf-8")
    units = [
        TranslationUnit(
            id="strings#same-a",
            source="Same",
            target="Igual A",
            status=UnitStatus.MT,
            kind="string",
            confidence=0.5,
        ),
        TranslationUnit(
            id="strings#same-b",
            source="Same",
            target="Igual B",
            status=UnitStatus.MT,
            kind="string",
            confidence=0.8,
        ),
        TranslationUnit(
            id="strings#other",
            source="Other",
            target="Otro",
            status=UnitStatus.MT,
            kind="string",
            confidence=0.5,
        ),
    ]
    if with_dialogue:
        units.insert(
            0,
            TranslationUnit(
                id="start#0",
                source="Hello",
                target="Hola",
                status=UnitStatus.MT,
                kind="dialogue",
            ),
        )
    return workspace, units


def test_strings_consolidated_and_deduplicated(tmp_path: Path) -> None:
    workspace, units = _duplicate_workspace(tmp_path, with_dialogue=True)
    game = _game(tmp_path)
    inject(game, units, workspace, {"overwrite": True})
    tl = game / "game" / "tl" / "spanish"
    a_text = (tl / "a.rpy").read_text(encoding="utf-8")
    b_text = (tl / "b.rpy").read_text(encoding="utf-8")
    zz_bytes = (tl / "zz_linguaforge_strings.rpy").read_bytes()
    zz = zz_bytes.decode("utf-8")
    assert "translate spanish start:" in a_text
    assert "Hola" in a_text
    assert "translate spanish strings:" not in a_text
    assert "translate spanish strings:" not in b_text
    assert not zz_bytes.startswith(b"\xef\xbb\xbf")
    assert zz.count("translate spanish strings:") == 1
    assert zz.count('old "Same"') == 1
    assert zz.count('old "Other"') == 1
    assert zz.count('old "') == 2
    assert zz.count('new "') == 2
    assert "Igual B" in zz
    assert "Igual A" not in zz
    assert "Otro" in zz


@pytest.mark.sdk
def test_duplicate_strings_lint_after_inject(
    tmp_path: Path, sdk_path: Path
) -> None:
    game = tmp_path / "game"
    shutil.copytree(SAMPLE, game)
    (game / "game" / "duplicate_a.rpy").write_text(
        'define DUPLICATE_A = _("Duplicate interface line.")\n',
        encoding="utf-8",
    )
    (game / "game" / "duplicate_b.rpy").write_text(
        'define DUPLICATE_B = _("Duplicate interface line.")\n',
        encoding="utf-8",
    )
    workspace = tmp_path / "work"
    generated = workspace / "tl_generated" / "spanish"
    generated.mkdir(parents=True)
    block = (
        "translate spanish strings:\n"
        "\n"
        '    old "Duplicate interface line."\n'
        '    new ""\n'
    )
    (generated / "a.rpy").write_text(block, encoding="utf-8")
    (generated / "b.rpy").write_text(block, encoding="utf-8")
    units = [
        TranslationUnit(
            id="strings#duplicate",
            source="Duplicate interface line.",
            target="Línea duplicada.",
            status=UnitStatus.MT,
            kind="string",
        )
    ]
    inject(game, units, workspace, {"overwrite": True})
    tl = game / "game" / "tl" / "spanish"
    assert "translate spanish strings:" not in (
        tl / "a.rpy"
    ).read_text(encoding="utf-8")
    assert "translate spanish strings:" not in (
        tl / "b.rpy"
    ).read_text(encoding="utf-8")
    zz = (tl / "zz_linguaforge_strings.rpy").read_text(encoding="utf-8")
    assert zz.count('old "Duplicate interface line."') == 1
    env = {
        **os.environ,
        "SDL_VIDEODRIVER": "dummy",
        "SDL_AUDIODRIVER": "dummy",
    }
    completed = subprocess.run(
        [str(sdk_path / "renpy.sh"), str(game), "lint"],
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    output = completed.stdout + completed.stderr
    assert "already exists" not in output


def test_nested_dialogue_file_is_cleaned(tmp_path: Path) -> None:
    workspace = tmp_path / "work"
    generated = (
        workspace
        / "tl_generated"
        / "spanish"
        / "g_script"
        / "quests"
    )
    generated.mkdir(parents=True)
    text = (
        "translate spanish jeny_quest_0_1_19:\n"
        "\n"
        '    # e "Hello"\n'
        '    e ""\n'
        "\n"
        "translate spanish strings:\n"
        "\n"
        '    old "Back"\n'
        '    new ""\n'
    )
    (generated / "jeny_quest_0_1_19.rpy").write_text(
        text, encoding="utf-8"
    )
    units = [
        TranslationUnit(
            id="jeny_quest_0_1_19#0",
            source="Hello",
            target="Hola",
            status=UnitStatus.MT,
            kind="dialogue",
        ),
        TranslationUnit(
            id="strings#back",
            source="Back",
            target="Atrás",
            status=UnitStatus.MT,
            kind="string",
        ),
    ]
    game = _game(tmp_path)
    inject(game, units, workspace, {"overwrite": True})
    dialogue = (
        game
        / "game"
        / "tl"
        / "spanish"
        / "g_script"
        / "quests"
        / "jeny_quest_0_1_19.rpy"
    )
    output = dialogue.read_text(encoding="utf-8")
    assert "translate spanish jeny_quest_0_1_19:" in output
    assert "Hola" in output
    assert "strings:" not in output
    assert 'old "Back"' not in output
    zz = (
        game / "game" / "tl" / "spanish" / "zz_linguaforge_strings.rpy"
    ).read_text(encoding="utf-8")
    assert zz.count('old "Back"') == 1
    assert "Atrás" in zz


def test_invalid_dialogue_output_raises(tmp_path: Path) -> None:
    workspace = tmp_path / "work"
    generated = workspace / "tl_generated" / "spanish"
    generated.mkdir(parents=True)
    (generated / "bad.rpy").write_text(
        "translate spanish strings :\n"
        "\n"
        '    old "X"\n'
        '    new "Y"\n',
        encoding="utf-8",
    )
    game = _game(tmp_path)
    with pytest.raises(InjectionError, match="validación interna"):
        inject(game, [], workspace, {"overwrite": True})
    assert not (game / "game" / "tl").exists()


def _build_rpa2(path: Path, files: dict[str, bytes]) -> None:
    import pickle
    import zlib

    header = f"RPA-2.0 {'0' * 16}\n".encode("ascii")
    data = bytearray()
    index: dict[str, list[tuple[int, int]]] = {}
    for name, content in files.items():
        offset = len(header) + len(data)
        data.extend(content)
        index[name] = [(offset, len(content))]
    index_offset = len(header) + len(data)
    header = f"RPA-2.0 {index_offset:016x}\n".encode("ascii")
    path.write_bytes(
        header + bytes(data) + zlib.compress(pickle.dumps(index, protocol=4))
    )


def test_rpa_target_language_is_isolated(tmp_path: Path) -> None:
    workspace = _workspace(tmp_path)
    game = _game(tmp_path)
    _build_rpa2(
        game / "game" / "archive.rpa",
        {
            "tl/spanish/common.rpy": (
                "translate spanish strings:\n"
                "\n"
                '    old "Back"\n'
                '    new "Atrás"\n'
            ).encode("utf-8"),
        },
    )
    units = [
        TranslationUnit(
            id="strings#back",
            source="Back",
            target="Volver",
            status=UnitStatus.MT,
            kind="string",
        ),
        TranslationUnit(
            id="strings#unique",
            source="Unique",
            target="Único",
            status=UnitStatus.MT,
            kind="string",
        ),
    ]
    report = inject(game, units, workspace, {"overwrite": True})
    base = game / "game" / "tl"
    assert not (base / "spanish").exists()
    zz = (base / "spanish_lf" / "zz_linguaforge_strings.rpy").read_text(
        encoding="utf-8"
    )
    assert "translate spanish_lf strings:" in zz
    assert 'old "Back"' in zz
    assert 'old "Unique"' in zz
    assert "Volver" in zz
    script = (base / "spanish_lf" / "script.rpy").read_text(
        encoding="utf-8"
    )
    assert "translate spanish_lf" in script
    assert "translate spanish " not in script
    forced = game / "game" / "zz_linguaforge_language.rpy"
    assert forced in report.written_files
    forced_text = forced.read_text(encoding="utf-8")
    assert 'os.environ["RENPY_LANGUAGE"] = "spanish_lf"' in forced_text
    assert 'define config.language = "spanish_lf"' in forced_text


def test_dry_run_with_rpa_reports_isolated_language(tmp_path: Path) -> None:
    workspace = _workspace(tmp_path)
    game = _game(tmp_path)
    _build_rpa2(
        game / "game" / "archive.rpa",
        {
            "tl/spanish/common.rpy": (
                "translate spanish strings:\n"
                "\n"
                '    old "Back"\n'
                '    new ""\n'
            ).encode("utf-8"),
        },
    )
    units = [
        TranslationUnit(
            id="strings#back",
            source="Back",
            target="Volver",
            status=UnitStatus.MT,
            kind="string",
        )
    ]
    report = inject(game, units, workspace, {"dry_run": True})
    names = [path.name for path in report.written_files]
    assert "zz_linguaforge_strings.rpy" in names
    assert "zz_linguaforge_language.rpy" in names
    assert all(
        "spanish_lf" in str(path)
        for path in report.written_files
        if path.name != "zz_linguaforge_language.rpy"
    )
    forced = next(
        path
        for path in report.written_files
        if path.name == "zz_linguaforge_language.rpy"
    )
    assert "spanish_lf" not in forced.name
    assert not (game / "game" / "tl").exists()
    assert not forced.exists()


def test_inject_capture_is_opt_in_and_writes_wrapper(tmp_path: Path) -> None:
    workspace = _workspace(tmp_path)
    entries = _script_entries()
    unit = TranslationUnit(
        id=entries[0].unit_id,
        source=entries[0].source,
        target="Hola.",
        kind="dialogue",
        status=UnitStatus.MT,
    )
    game = _game(tmp_path)
    report = inject(game, [unit], workspace)
    capture = game / "game" / "zz_linguaforge_capture.rpy"
    assert not capture.exists()
    assert capture not in report.written_files

    report = inject(game, [unit], workspace, {"capture": True})
    assert capture.is_file()
    assert capture in report.written_files
    text = capture.read_text(encoding="utf-8")
    assert "translate_string" in text
    assert "zz_linguaforge_capture.json" in text
    assert "renpy.translation.translate_string = _lf_capture_translate" in text


def test_inject_capture_dry_run_reports_without_writing(tmp_path: Path) -> None:
    workspace = _workspace(tmp_path)
    entries = _script_entries()
    unit = TranslationUnit(
        id=entries[0].unit_id,
        source=entries[0].source,
        target="Hola.",
        kind="dialogue",
        status=UnitStatus.MT,
    )
    game = _game(tmp_path)
    report = inject(game, [unit], workspace, {"capture": True, "dry_run": True})
    capture = game / "game" / "zz_linguaforge_capture.rpy"
    assert capture in report.written_files
    assert not capture.exists()


def test_legacy_backup_inside_game_tl_is_moved_outside(tmp_path: Path) -> None:
    workspace = _workspace(tmp_path)
    entries = _script_entries()
    unit = TranslationUnit(
        id=entries[0].unit_id,
        source=entries[0].source,
        target="Hola.",
        kind="dialogue",
        status=UnitStatus.MT,
    )
    game = _game(tmp_path)
    legacy = game / "game" / "tl" / "spanish.bak-20260101-010203"
    legacy.mkdir(parents=True)
    (legacy / "old.txt").write_text("viejo", encoding="utf-8")
    report = inject(game, [unit], workspace)
    assert not legacy.exists()
    moved = list((game / "linguaforge_backups").glob("legacy-spanish.bak-*"))
    assert len(moved) == 1
    assert (moved[0] / "old.txt").is_file()


@pytest.mark.sdk
def test_inject_alias_language_lints(tmp_path: Path, sdk_path: Path) -> None:
    workspace = _workspace(tmp_path)
    game = _game(tmp_path)
    units = [
        TranslationUnit(
            id="strings#alias",
            source="Back",
            target="Atrás",
            status=UnitStatus.MT,
            kind="string",
        )
    ]
    inject(
        game,
        units,
        workspace,
        {
            "overwrite": True,
            "publish_language": "english_lf",
            "alias_language": "english",
            "set_default_language": True,
        },
    )
    tl = game / "game" / "tl" / "english_lf"
    assert (tl / "zz_linguaforge_strings.rpy").is_file()
    alias = game / "game" / "zz_linguaforge_language_alias.rpy"
    assert alias.is_file()
    assert "Language" in alias.read_text(encoding="utf-8")
    forced = game / "game" / "zz_linguaforge_language.rpy"
    assert "english_lf" in forced.read_text(encoding="utf-8")
    completed = subprocess.run(
        [str(sdk_path / "renpy.sh"), str(game), "lint"],
        env={
            **os.environ,
            "SDL_VIDEODRIVER": "dummy",
            "SDL_AUDIODRIVER": "dummy",
        },
        capture_output=True,
        text=True,
        timeout=300,
    )
    output = completed.stdout + completed.stderr
    assert completed.returncode == 0, output
    assert "already exists" not in output
