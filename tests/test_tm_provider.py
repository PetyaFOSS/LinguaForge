"""Proveedor de TM: exacta, difusa y registro de calidad."""

from __future__ import annotations

from pathlib import Path

import pytest

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.translation_memory import TMEntry, TranslationMemory
from linguaforge.providers.tm_provider import MACHINE_EXACT_CONFIDENCE, TMProvider


@pytest.fixture
def tm(tmp_path: Path) -> TranslationMemory:
    memory = TranslationMemory(tmp_path / "tm.sqlite")
    try:
        yield memory
    finally:
        memory.close()


def _provider(tm: TranslationMemory, **config: object) -> TMProvider:
    return TMProvider({"fuzzy_threshold": 0.85, **config}, tm=tm)


def _unit(unit_id: str, source: str, target: str | None = None,
          status: UnitStatus = UnitStatus.PENDING) -> TranslationUnit:
    return TranslationUnit(id=unit_id, source=source, target=target, status=status)


def test_exact_human(tm: TranslationMemory) -> None:
    tm.add(TMEntry("Hello", "Hola", quality="human"))
    results = _provider(tm).translate_batch([_unit("u1", "Hello")], "en", "es")

    assert len(results) == 1
    assert results[0].text == "Hola"
    assert results[0].status is UnitStatus.TM_EXACT
    assert results[0].confidence == 1.0
    assert results[0].final is True


def test_exact_machine(tm: TranslationMemory) -> None:
    tm.add(TMEntry("Hello", "Hola máquina", quality="machine"))
    results = _provider(tm).translate_batch([_unit("u1", "Hello")], "en", "es")

    assert results[0].text == "Hola máquina"
    assert results[0].status is UnitStatus.MT
    assert results[0].confidence == MACHINE_EXACT_CONFIDENCE
    assert results[0].final is True


def test_exact_prefers_human_when_both_exist(tm: TranslationMemory) -> None:
    tm.add(TMEntry("Hello", "Hola máquina", quality="machine"))
    tm.add(TMEntry("Hello", "Hola humana", quality="human"))
    results = _provider(tm).translate_batch([_unit("u1", "Hello")], "en", "es")

    assert results[0].text == "Hola humana"
    assert results[0].status is UnitStatus.TM_EXACT


def test_fuzzy_above_threshold(tm: TranslationMemory) -> None:
    tm.add(TMEntry("The quick brown fox", "El rápido zorro marrón"))
    results = _provider(tm).translate_batch(
        [_unit("u1", "The quick brown foz")], "en", "es"
    )

    assert len(results) == 1
    assert results[0].status is UnitStatus.TM_FUZZY
    assert results[0].final is False
    assert results[0].text == "El rápido zorro marrón"
    assert results[0].confidence >= 0.85


def test_fuzzy_below_threshold_returns_nothing(tm: TranslationMemory) -> None:
    tm.add(TMEntry("The quick brown fox", "El rápido zorro marrón"))
    results = _provider(tm, fuzzy_threshold=0.99).translate_batch(
        [_unit("u1", "Something completely different")], "en", "es"
    )

    assert results == []


def test_record_only_reviewed_and_mt(tm: TranslationMemory) -> None:
    units = [
        _unit("r", "Reviewed", "Revisado", UnitStatus.REVIEWED),
        _unit("m", "Machine", "Máquina", UnitStatus.MT),
        _unit("p", "Pending", "Pendiente", UnitStatus.PENDING),
        _unit("e", "Error", "Error", UnitStatus.ERROR),
        _unit("g", "Glossary", "Glosario", UnitStatus.GLOSSARY),
        _unit("x", "TmExact", "TmExacta", UnitStatus.TM_EXACT),
        _unit("f", "TmFuzzy", "TmDifusa", UnitStatus.TM_FUZZY),
        _unit("n", "NoTarget", None, UnitStatus.MT),
    ]

    saved = _provider(tm).record(units, "en", "es", project="demo")

    assert saved == 2
    assert tm.lookup_exact("Reviewed").quality == "human"
    assert tm.lookup_exact("Machine").quality == "machine"
    for source in ("Pending", "Error", "Glossary", "TmExact", "TmFuzzy", "NoTarget"):
        assert tm.lookup_exact(source) is None


def test_machine_does_not_displace_human(tm: TranslationMemory) -> None:
    tm.add(TMEntry("Hello", "Hola humana", quality="human"))
    unit = _unit("m", "Hello", "Hola de máquina", UnitStatus.MT)

    saved = _provider(tm).record([unit], "en", "es")

    assert saved == 0
    entry = tm.lookup_exact("Hello")
    assert entry is not None
    assert entry.target == "Hola humana"
    assert entry.quality == "human"


def test_is_available_without_tm() -> None:
    available, reason = TMProvider({}).is_available()
    assert available is False
    assert "memoria" in reason
