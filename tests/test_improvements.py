"""Pruebas de las mejoras: conservación al reextraer, pantallas .rpy, revisión y TM compartida."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import lf_gui_core as gui_core  # noqa: E402

from linguaforge.cli import main  # noqa: E402
from linguaforge.core import pipeline  # noqa: E402
from linguaforge.core.glossary import Glossary, GlossaryEntry  # noqa: E402
from linguaforge.core.models import (  # noqa: E402
    ExtractionResult,
    TranslationUnit,
    UnitStatus,
)
from linguaforge.core.project import Project  # noqa: E402
from linguaforge.core.translation_memory import TMEntry, TranslationMemory  # noqa: E402
from linguaforge.platform import shared_glossary_path, shared_tm_path  # noqa: E402
from linguaforge.plugins.renpy import extractor, injector  # noqa: E402
from linguaforge.plugins.renpy.extractor import (  # noqa: E402
    extract,
    screen_literals_from_rpy_text,
)
from linguaforge.providers.tm_provider import TMProvider  # noqa: E402




def test_merge_extracted_units_conserva_traducciones() -> None:
    previous = [
        TranslationUnit(
            id="a#0",
            source="Hello",
            target="Hola",
            status=UnitStatus.REVIEWED,
            provider="manual",
            notes="revisada",
            confidence=1.0,
        ),
        TranslationUnit(
            id="a#1",
            source="Old",
            target="Viejo",
            status=UnitStatus.MT,
            provider="argos",
            confidence=0.5,
        ),
        TranslationUnit(
            id="strings#x",
            source="Same",
            target="Igual",
            status=UnitStatus.MT,
            provider="argos",
            confidence=0.5,
        ),
    ]
    extracted = [
        TranslationUnit(id="a#0", source="Hello", kind="dialogue"),
        TranslationUnit(id="a#1", source="Changed", kind="dialogue"),
        TranslationUnit(id="strings#x", source="Same", kind="string"),
        TranslationUnit(id="new#0", source="New", kind="dialogue"),
    ]
    merged, preserved = pipeline.merge_extracted_units(previous, extracted)
    assert preserved == 2
    assert merged[0].target == "Hola"
    assert merged[0].status is UnitStatus.REVIEWED
    assert merged[0].notes == "revisada"
    assert merged[0].provider == "manual"
    assert merged[1].target is None
    assert merged[1].status is UnitStatus.PENDING
    assert merged[2].target == "Igual"
    assert merged[2].status is UnitStatus.MT
    assert merged[3].status is UnitStatus.PENDING


def test_pipeline_extract_conserva_trabajo_previo(
    tmp_path: Path, sample_game: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    project = Project.create(tmp_path / "proj", sample_game)
    project.save_units(
        [
            TranslationUnit(
                id="start#0",
                source="Old line",
                target="Línea vieja",
                status=UnitStatus.REVIEWED,
                kind="dialogue",
            ),
            TranslationUnit(
                id="strings#old",
                source="Keep",
                target="Mantener",
                status=UnitStatus.MT,
                kind="string",
            ),
        ],
        engine="renpy",
    )

    class FakeEngine:
        id = "renpy"

        def extract(self, path, workspace, options):
            return ExtractionResult(
                units=[
                    TranslationUnit(
                        id="start#0",
                        source="Old line",
                        kind="dialogue",
                    ),
                    TranslationUnit(
                        id="strings#old",
                        source="Keep",
                        kind="string",
                    ),
                    TranslationUnit(
                        id="start#1",
                        source="Brand new",
                        kind="dialogue",
                    ),
                ]
            )

    monkeypatch.setattr(
        pipeline, "_engine_for", lambda project, engine_id=None: (FakeEngine(), None)
    )
    try:
        result = pipeline.extract(project)
        saved = project.load_units()
    finally:
        project.close()
    assert [unit.target for unit in saved] == ["Línea vieja", "Mantener", None]
    assert saved[0].status is UnitStatus.REVIEWED
    assert saved[1].status is UnitStatus.MT
    assert saved[2].status is UnitStatus.PENDING
    assert any("traducciones previas conservadas" in w for w in result.warnings)




def test_screen_literals_from_rpy_text() -> None:
    text = (
        "screen start_menu():\n"
        "    vbox:\n"
        '        text "Plain screen text" size 20\n'
        '        textbutton _("Start game") action Start()\n'
        '        label "Chapter One"\n'
        "        if flag:\n"
        '            text """Triple text"""\n'
        '        tooltip "Tooltip text"\n'
        '        alt "Alt text"\n'
        '        text "Dynamic " + value\n'
        '        text _("Wrapped")\n'
        '        text "[player] name"\n'
        '        $ x = "not screen"\n'
        "        python:\n"
        '            y = "also not"\n'
        '        # text "comment"\n'
        '    text "After\n'
        "\n"
        "screen second():\n"
        "    text 'Single quoted' # comment\n"
    )
    assert screen_literals_from_rpy_text(text) == [
        ("Plain screen text", 3),
        ("Chapter One", 5),
        ("Triple text", 7),
        ("Tooltip text", 8),
        ("Alt text", 9),
        ("[player] name", 12),
        ("Single quoted", 20),
    ]


def test_extract_screen_literals_with_fake_sdk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "juego"
    game = root / "game"
    game.mkdir(parents=True)
    (game / "script.rpy").write_text("label start:\n    return\n", encoding="utf-8")
    (game / "screens.rpy").write_text(
        "screen plain():\n"
        '    text "Plain screen literal"\n'
        '    textbutton "Plain button" action NullAction()\n'
        '    text _("Already translated by SDK")\n',
        encoding="utf-8",
    )
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    launcher.write_text(
        "#!/bin/sh\n"
        'if [ "$2" = "translate" ]; then\n'
        '  mkdir -p "$1/game/tl/spanish"\n'
        '  printf \'translate spanish strings:\\n\\n    old "Already translated by SDK"\\n    new ""\\n\' > "$1/game/tl/spanish/screens.rpy"\n'
        "  exit 0\n"
        "fi\n"
        'echo "Ren\'Py 8.4.1.25072401"\n',
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    result = extract(root, tmp_path / "work", {"sdk": sdk})
    sources = {unit.source for unit in result.units}
    assert "Plain screen literal" in sources
    assert "Plain button" in sources
    assert "Already translated by SDK" in sources
    screen_units = [
        unit
        for unit in result.units
        if unit.notes == "cadena de pantalla (.rpy)"
    ]
    assert {unit.source for unit in screen_units} == {
        "Plain screen literal",
        "Plain button",
    }
    assert any("pantallas: 2 cadenas" in w for w in result.warnings)


@pytest.mark.sdk
def test_real_sdk_extracts_and_injects_screen_literals(
    tmp_path: Path, sdk_path: Path
) -> None:
    game = tmp_path / "juego"
    (game / "game").mkdir(parents=True)
    (game / "game" / "script.rpy").write_text(
        'label start:\n    "Hello dialogue."\n    return\n', encoding="utf-8"
    )
    (game / "game" / "screens.rpy").write_text(
        "screen plain_probe():\n"
        '    vbox:\n'
        '        text "Plain screen literal"\n'
        '        textbutton "Plain button" action NullAction()\n',
        encoding="utf-8",
    )
    workspace = tmp_path / "work"
    result = extract(game, workspace, {"sdk": sdk_path})
    by_source = {unit.source: unit for unit in result.units}
    assert "Plain screen literal" in by_source
    assert "Plain button" in by_source
    for unit in result.units:
        if unit.source in {"Plain screen literal", "Plain button"}:
            unit.target = "ES " + unit.source
            unit.status = UnitStatus.REVIEWED
    report = injector.inject(
        game,
        result.units,
        workspace,
        {"overwrite": True, "set_default_language": True},
    )
    assert report.written_files
    zz = (
        game / "game" / "tl" / "spanish" / "zz_linguaforge_strings.rpy"
    ).read_text(encoding="utf-8")
    assert 'old "Plain screen literal"' in zz
    assert "ES Plain screen literal" in zz
    probe = game / "game" / "zz_probe_review.rpy"
    probe.write_text(
        "init 999 python:\n"
        "    import io, os\n"
        "    try:\n"
        "        renpy.change_language('spanish')\n"
        "    except Exception:\n"
        "        pass\n"
        "    with io.open(os.environ['LF_PROBE'], 'w', encoding='utf-8') as f:\n"
        "        f.write(renpy.translation.translate_string('Plain screen literal'))\n",
        encoding="utf-8",
    )
    result_file = tmp_path / "probe.txt"
    completed = subprocess.run(
        [str(sdk_path / "renpy.sh"), str(game), "lint"],
        env={
            **os.environ,
            "SDL_VIDEODRIVER": "dummy",
            "SDL_AUDIODRIVER": "dummy",
            "LF_PROBE": str(result_file),
        },
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr[-1000:]
    assert result_file.read_text(encoding="utf-8") == "ES Plain screen literal"




def test_tm_provider_uses_shared_memory(tmp_path: Path) -> None:
    project_tm = TranslationMemory(tmp_path / "project.sqlite")
    shared = TranslationMemory(tmp_path / "shared.sqlite")
    try:
        shared.add(TMEntry("Hello", "Hola compartida", quality="human"))
        provider = TMProvider(
            {"fuzzy_threshold": 0.85},
            tm=project_tm,
            shared_tm=shared,
        )
        results = provider.translate_batch(
            [TranslationUnit(id="u1", source="Hello")], "en", "es"
        )
        assert len(results) == 1
        assert results[0].text == "Hola compartida"
        assert results[0].status is UnitStatus.TM_EXACT
        assert results[0].confidence == 1.0
        provider.record(
            [
                TranslationUnit(
                    id="u1",
                    source="Hello",
                    target="Otra máquina",
                    status=UnitStatus.MT,
                )
            ],
            "en",
            "es",
        )
        entry = shared.lookup_exact("Hello")
        assert entry is not None and entry.quality == "human"
        assert entry.target == "Hola compartida"
    finally:
        project_tm.close()
        shared.close()


def test_shared_tm_glossary_between_projects(
    tmp_path: Path, sample_game: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.delenv("LINGUAFORGE_SHARED", raising=False)
    shared_glossary = shared_glossary_path(windows=False)
    shared_glossary.parent.mkdir(parents=True, exist_ok=True)
    Glossary([GlossaryEntry("Hello", "Hola compartida", priority=5)]).save(
        shared_glossary
    )

    first = Project.create(tmp_path / "first", sample_game)
    second = Project.create(tmp_path / "second", sample_game)
    try:
        first_glossary = pipeline.effective_glossary(first, shared=True)
        assert first_glossary.lookup_exact("Hello").target == "Hola compartida"
        assert (
            pipeline.effective_glossary(first, shared=False).lookup_exact("Hello")
            is None
        )
        first.save_units(
            [
                TranslationUnit(
                    id="u1",
                    source="Goodbye",
                    target="Adiós compartido",
                    status=UnitStatus.MT,
                )
            ],
            engine="test",
        )
        first.tm.add(
            TMEntry("Goodbye", "Adiós compartido", quality="machine")
        )
        shared_tm = first.shared_tm
        shared_tm.add(TMEntry("Goodbye", "Adiós compartido", quality="machine"))
        assert shared_tm_path(windows=False).is_file()

        second.save_units(
            [
                TranslationUnit(
                    id="u1",
                    source="Goodbye",
                    target=None,
                    status=UnitStatus.PENDING,
                )
            ],
            engine="test",
        )
        report = pipeline.translate(
            second,
            chain=["glossary", "tm", "manual"],
            offline=True,
            shared=True,
        )
        assert report.units[0].target == "Adiós compartido"
        assert report.units[0].provider == "tm"
        assert len(report.units) == 1
    finally:
        first.close()
        second.close()


def test_review_import_marks_unchanged_and_shared_human(
    tmp_path: Path, sample_game: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.delenv("LINGUAFORGE_SHARED", raising=False)
    project = Project.create(tmp_path / "proj", sample_game)
    project.save_units(
        [
            TranslationUnit(
                id="u1",
                source="Hello",
                target="Hola",
                status=UnitStatus.MT,
            )
        ],
        engine="test",
    )
    try:
        report = pipeline.review_import(
            project,
            [{"id": "u1", "target": "Hola"}],
            mark_unchanged=True,
            shared=True,
        )
        assert report.updated == ["u1"]
        units = project.load_units()
        assert units[0].status is UnitStatus.REVIEWED
        shared = project.shared_tm
        entry = shared.lookup_exact("Hello")
        assert entry is not None and entry.quality == "human"
        assert entry.target == "Hola"
    finally:
        project.close()


def test_cli_shared_flags_work(
    tmp_path: Path, sample_game: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    project = Project.create(tmp_path / "proj", sample_game)
    project.close()
    glossary_file = tmp_path / "glossary.csv"
    Glossary([GlossaryEntry("cat", "gato")]).save(glossary_file)
    assert main(
        [
            "glossary",
            "import",
            str(glossary_file),
            "--project",
            str(tmp_path / "proj"),
            "--shared",
        ]
    ) == 0
    assert shared_glossary_path(windows=False).is_file()
    exported = tmp_path / "shared_export.csv"
    assert main(
        [
            "glossary",
            "export",
            str(exported),
            "--project",
            str(tmp_path / "proj"),
            "--shared",
        ]
    ) == 0
    assert Glossary.load(exported).lookup_exact("cat").target == "gato"




def test_filter_review_units_and_shared_env(tmp_path: Path) -> None:
    units = [
        {"id": "u1", "status": "pending", "source": "Hello", "target": ""},
        {
            "id": "u2",
            "status": "mt",
            "source": "World",
            "target": "Mundo",
        },
        {
            "id": "u3",
            "status": "reviewed",
            "source": "Hello there",
            "target": "Hola",
        },
        {"id": "u4", "status": "error", "source": "Oops", "target": "Oops"},
    ]
    visible, total = gui_core.filter_review_units(units, "", "all", limit=10)
    assert total == 4 and len(visible) == 4
    visible, total = gui_core.filter_review_units(units, "hello", "all")
    assert total == 2 and {unit["id"] for unit in visible} == {"u1", "u3"}
    visible, total = gui_core.filter_review_units(units, "", "pending")
    assert total == 1 and visible[0]["id"] == "u1"
    visible, total = gui_core.filter_review_units(units, "", "all", limit=2)
    assert total == 4 and len(visible) == 2
    conf = tmp_path / "launcher.conf"
    gui_core.write_conf(
        conf,
        {"GAME": "/juego", "SHARED": "1"},
    )
    assert gui_core.read_conf(conf)["SHARED"] == "1"
    pair = gui_core.Pair("en", "es", "spanish", "Inglés a Español")
    env = gui_core.build_env(
        {},
        game=tmp_path / "j",
        sdk=tmp_path / "s",
        engine="opus_base",
        pair=pair,
        shared=True,
    )
    assert env["LF_SHARED"] == "1"
    off = gui_core.build_env(
        {"LF_SHARED": "1"},
        game=tmp_path / "j",
        sdk=tmp_path / "s",
        engine="opus_base",
        pair=pair,
        shared=False,
    )
    assert "LF_SHARED" not in off

def test_shared_env_accepts_lf_shared(
    tmp_path: Path, sample_game: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LF_SHARED", "1")
    monkeypatch.delenv("LINGUAFORGE_SHARED", raising=False)
    project = Project.create(tmp_path / "shared_env", sample_game)
    try:
        assert pipeline.shared_enabled(project) is True
    finally:
        project.close()
