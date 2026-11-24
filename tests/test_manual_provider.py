"""Proveedor manual: revisión, CSV e importación."""

from __future__ import annotations

import csv
from pathlib import Path

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.translation_memory import TranslationMemory
from linguaforge.providers.manual_provider import (
    CSV_HEADER,
    ManualProvider,
    ImportReport,
)


def _unit(unit_id: str, source: str, target: str | None = None,
          status: UnitStatus = UnitStatus.PENDING,
          speaker: str | None = None) -> TranslationUnit:
    return TranslationUnit(
        id=unit_id,
        source=source,
        target=target,
        status=status,
        speaker=speaker,
    )


def test_translate_batch_returns_nothing() -> None:
    provider = ManualProvider({})
    assert provider.translate_batch([_unit("u1", "Hello")], "en", "es") == []


def test_needs_review_filters_mt_and_fuzzy() -> None:
    units = [
        _unit("m", "MT", "Hola", UnitStatus.MT),
        _unit("f", "Fuzzy", "Hola", UnitStatus.TM_FUZZY),
        _unit("r", "Reviewed", "Hola", UnitStatus.REVIEWED),
        _unit("p", "Pending"),
    ]
    assert [unit.id for unit in ManualProvider.needs_review(units)] == ["m", "f"]


def test_export_rows_fields() -> None:
    rows = ManualProvider.export_rows(
        [_unit("u1", "Hello", "Hola", UnitStatus.REVIEWED, speaker="e")]
    )
    assert rows == [
        {
            "id": "u1",
            "status": "reviewed",
            "speaker": "e",
            "source": "Hello",
            "target": "Hola",
            "notes": "",
        }
    ]


def test_csv_roundtrip_with_special_text(tmp_path: Path) -> None:
    unit = _unit(
        "u1",
        'He said "hi",\nand left',
        'Dijo "hola",\nñand ¿qué tal? ¡bien!',
        UnitStatus.REVIEWED,
        speaker="narrator",
    )
    path = tmp_path / "review.csv"
    ManualProvider.write_csv([unit], path)

    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == ",".join(CSV_HEADER)

    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows == ManualProvider.export_rows([unit])


def test_apply_import_updates_and_reports(tmp_path: Path) -> None:
    units = [
        _unit("u1", "Hello", "Viejo", UnitStatus.MT),
        _unit("u2", "Bye", None, UnitStatus.PENDING),
    ]
    memory = TranslationMemory(tmp_path / "tm.sqlite")
    provider = ManualProvider({})

    report = provider.apply_import(
        units,
        [
            {"id": "u1", "target": "Nuevo"},
            {"id": "u2", "target": ""},
            {"id": "desconocido", "target": "x"},
        ],
        tm=memory,
        src_lang="en",
        tgt_lang="es",
    )

    assert isinstance(report, ImportReport)
    assert report.updated == ["u1"]
    assert report.unchanged == 1
    assert report.unknown_ids == ["desconocido"]
    assert units[0].target == "Nuevo"
    assert units[0].status is UnitStatus.REVIEWED
    assert units[1].status is UnitStatus.PENDING
    entry = memory.lookup_exact("Hello")
    assert entry is not None
    assert entry.target == "Nuevo"
    assert entry.quality == "human"
    memory.close()


def test_apply_import_without_tm(tmp_path: Path) -> None:
    units = [_unit("u1", "Hello", "Viejo", UnitStatus.MT)]
    report = ManualProvider({}).apply_import(
        units,
        [{"id": "u1", "target": "Nuevo"}],
    )
    assert report.updated == ["u1"]
    assert units[0].target == "Nuevo"
    assert units[0].status is UnitStatus.REVIEWED
