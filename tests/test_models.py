"""Fase 0: los tipos de la sección 5 se instancian con sus campos reales."""

from __future__ import annotations

from pathlib import Path

from linguaforge.core.models import (
    DetectionResult,
    ExtractionResult,
    InjectionReport,
    ProviderResult,
    TranslationUnit,
    UnitStatus,
)


def test_detection_result_defaults() -> None:
    result = DetectionResult(engine_id="renpy", confidence=0.95, details={"game": True})
    assert result.engine_id == "renpy"
    assert result.confidence == 0.95
    assert result.details == {"game": True}


def test_extraction_result_with_units() -> None:
    unit = TranslationUnit(id="start#0", source="Hello", speaker="e")
    result = ExtractionResult(units=[unit], warnings=["aviso"])
    assert result.units[0].status is UnitStatus.PENDING
    assert result.warnings == ["aviso"]
    assert ExtractionResult(units=[]).warnings == []


def test_injection_report_defaults() -> None:
    report = InjectionReport(written_files=[Path("game/tl/spanish/script.rpy")])
    assert report.written_files == [Path("game/tl/spanish/script.rpy")]
    assert report.backup_path is None
    assert report.warnings == []
    assert report.errors == []


def test_provider_result_and_status_values() -> None:
    provider_result = ProviderResult(unit_id="start#0", text="Hola", confidence=1.0)
    assert provider_result.status is UnitStatus.MT
    assert provider_result.final is False
    assert UnitStatus.GLOSSARY.value == "glossary"
    assert UnitStatus.TM_EXACT.value == "tm_exact"
    assert UnitStatus.TM_FUZZY.value == "tm_fuzzy"
