"""Pipeline con proveedores falsos, idempotencia y reanudación."""

from __future__ import annotations

from pathlib import Path

from linguaforge.core import pipeline
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.project import Project

FAKE_PROVIDER = '''
import os

from linguaforge.core.models import ProviderResult, UnitStatus
from linguaforge.providers.base import TranslationProvider


class FakeProvider(TranslationProvider):
    id = "fake"

    def is_available(self):
        return True, ""

    def supports(self, src_lang, tgt_lang):
        return True

    def translate_batch(self, units, src_lang, tgt_lang):
        fail_on = os.environ.get("FAKE_FAIL_ON", "")
        log = os.environ.get("FAKE_PROVIDER_LOG")
        results = []
        for unit in units:
            if log:
                with open(log, "a", encoding="utf-8") as handle:
                    handle.write(unit.source + "\\n")
            if fail_on and unit.source == fail_on:
                raise RuntimeError("fallo simulado")
            results.append(
                ProviderResult(
                    unit.id,
                    "FAKE:" + unit.source,
                    0.9,
                    final=True,
                    status=UnitStatus.MT,
                )
            )
        return results
'''


def _install_fake_provider(tmp_path: Path, monkeypatch) -> Path:
    config_home = tmp_path / "config"
    plugin_dir = config_home / "linguaforge" / "plugins"
    plugin_dir.mkdir(parents=True)
    (plugin_dir / "fake_provider.py").write_text(FAKE_PROVIDER, encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    monkeypatch.setenv("APPDATA", str(config_home))
    return plugin_dir


def _units() -> list[TranslationUnit]:
    return [
        TranslationUnit("one", "One"),
        TranslationUnit("two", "Two"),
        TranslationUnit("three", "Three"),
    ]


def test_effective_source_lang_detects_russian_text() -> None:
    russian = [
        TranslationUnit(f"u{i}", "Привет, мир") for i in range(5)
    ]
    assert pipeline._effective_source_lang(russian, "en") == "ru"
    assert pipeline._effective_source_lang(russian, "es") == "es"
    english = [
        TranslationUnit(f"u{i}", "Hello world") for i in range(5)
    ]
    assert pipeline._effective_source_lang(english, "en") == "en"


def test_translate_records_machine_and_is_idempotent(
    tmp_path: Path,
    sample_game: Path,
    monkeypatch,
) -> None:
    _install_fake_provider(tmp_path, monkeypatch)
    log = tmp_path / "calls.log"
    monkeypatch.setenv("FAKE_PROVIDER_LOG", str(log))
    project = Project.create(tmp_path / "proj", sample_game)
    project.save_units(_units(), engine="test")
    try:
        report = pipeline.translate(project, chain=["fake"])
        assert [unit.status for unit in report.units] == [UnitStatus.MT] * 3
        assert len(log.read_text(encoding="utf-8").splitlines()) == 3
        assert project.tm.lookup_exact("One").quality == "machine"

        second = pipeline.translate(project, chain=["fake"])
        assert len(log.read_text(encoding="utf-8").splitlines()) == 3
        assert [unit.status for unit in second.units] == [UnitStatus.MT] * 3

        pipeline.translate(project, chain=["fake"], force=True)
        assert len(log.read_text(encoding="utf-8").splitlines()) == 6
    finally:
        project.close()


def test_resume_after_interruption(
    tmp_path: Path,
    sample_game: Path,
    monkeypatch,
) -> None:
    _install_fake_provider(tmp_path, monkeypatch)
    log = tmp_path / "calls.log"
    monkeypatch.setenv("FAKE_PROVIDER_LOG", str(log))
    monkeypatch.setenv("FAKE_FAIL_ON", "Two")
    project = Project.create(tmp_path / "proj", sample_game)
    project.config.chain.batch_size = 1
    project.save_units(_units(), engine="test")
    try:
        first = pipeline.translate(project, chain=["fake"])
        assert [unit.status for unit in first.units] == [
            UnitStatus.MT,
            UnitStatus.PENDING,
            UnitStatus.MT,
        ]
        persisted = project.load_units()
        assert [unit.status for unit in persisted] == [
            UnitStatus.MT,
            UnitStatus.PENDING,
            UnitStatus.MT,
        ]

        monkeypatch.delenv("FAKE_FAIL_ON")
        second = pipeline.translate(project, chain=["fake"])
        assert [unit.status for unit in second.units] == [UnitStatus.MT] * 3
        assert len(log.read_text(encoding="utf-8").splitlines()) == 4
        assert project.tm.lookup_exact("Two").quality == "machine"
    finally:
        project.close()


def test_offline_rejects_network_provider(
    tmp_path: Path,
    sample_game: Path,
    monkeypatch,
) -> None:
    plugin_dir = _install_fake_provider(tmp_path, monkeypatch)
    (plugin_dir / "net_provider.py").write_text(
        '''
from linguaforge.providers.base import TranslationProvider


class NetProvider(TranslationProvider):
    id = "net"
    requires_network = True

    def is_available(self):
        return True, ""

    def supports(self, src_lang, tgt_lang):
        return True

    def translate_batch(self, units, src_lang, tgt_lang):
        return []
''',
        encoding="utf-8",
    )
    project = Project.create(tmp_path / "proj", sample_game)
    try:
        try:
            pipeline.translate(project, chain=["net"], offline=True)
        except Exception as exc:
            assert "offline" in str(exc)
        else:
            raise AssertionError("se esperaba ProviderUnavailableError")
    finally:
        project.close()


def test_untranslated_detection_is_conservative() -> None:
    from linguaforge.core.models import TranslationUnit
    from linguaforge.core.pipeline import _looks_untranslated

    assert _looks_untranslated(
        TranslationUnit(id="a", source="Hello there", target="Hello there")
    )
    assert _looks_untranslated(
        TranslationUnit(
            id="b",
            source="Hola",
            target="I will go with you and the others",
        )
    )
    assert not _looks_untranslated(
        TranslationUnit(
            id="c",
            source="Hello",
            target="Voy a ir contigo y con los demás",
        )
    )
    assert not _looks_untranslated(
        TranslationUnit(id="d", source="Sayori", target="Sayori")
    )


def test_dedupe_repeated_dialogue_same_speaker() -> None:
    from linguaforge.core.models import TranslationUnit, UnitStatus
    from linguaforge.core.pipeline import _dedupe_translation_units

    units = [
        TranslationUnit(
            id="a",
            source="Same line",
            speaker="e",
            context_prev="before",
            status=UnitStatus.PENDING,
        ),
        TranslationUnit(
            id="b",
            source="Same line",
            speaker="e",
            context_prev="before",
            status=UnitStatus.PENDING,
        ),
        TranslationUnit(
            id="c",
            source="Same line",
            speaker="other",
            context_prev="before",
            status=UnitStatus.PENDING,
        ),
    ]
    representatives, aliases = _dedupe_translation_units(units, force=False)
    assert [unit.id for unit in representatives] == ["a", "c"]
    assert [(duplicate.id, representative.id) for duplicate, representative in aliases] == [
        ("b", "a")
    ]


def test_translate_dedupes_same_line_and_fans_out(
    tmp_path: Path, sample_game: Path, monkeypatch
) -> None:
    _install_fake_provider(tmp_path, monkeypatch)
    log = tmp_path / "calls.log"
    monkeypatch.setenv("FAKE_PROVIDER_LOG", str(log))
    project = Project.create(tmp_path / "proj", sample_game)
    project.save_units(
        [
            TranslationUnit(
                "a", "Same line", speaker="e", context_prev="before"
            ),
            TranslationUnit(
                "b", "Same line", speaker="e", context_prev="before"
            ),
            TranslationUnit(
                "c", "Other line", speaker="e", context_prev="before"
            ),
        ],
        engine="test",
    )
    try:
        report = pipeline.translate(project, chain=["fake"])
        assert len(log.read_text(encoding="utf-8").splitlines()) == 2
        assert [unit.target for unit in report.units] == [
            "FAKE:Same line",
            "FAKE:Same line",
            "FAKE:Other line",
        ]
        assert all(unit.status is UnitStatus.MT for unit in report.units)
    finally:
        project.close()
