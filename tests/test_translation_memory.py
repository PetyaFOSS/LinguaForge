"""Memoria de traducción: WAL, normalización, difusa e import/export."""

from __future__ import annotations

from pathlib import Path

import pytest

from linguaforge.core import translation_memory as tm_module
from linguaforge.core.errors import TranslationMemoryError
from linguaforge.core.translation_memory import TMEntry, TranslationMemory


@pytest.fixture
def tm(tmp_path: Path) -> TranslationMemory:
    memory = TranslationMemory(tmp_path / "tm.sqlite")
    try:
        yield memory
    finally:
        memory.close()


def test_journal_mode_is_wal(tm: TranslationMemory) -> None:
    assert tm.journal_mode == "wal"


def test_exact_lookup_normalizes_whitespace(tm: TranslationMemory) -> None:
    tm.add(TMEntry("Hello   world", "Hola mundo"))
    found = tm.lookup_exact("  Hello\nworld  ")
    assert found is not None
    assert found.target == "Hola mundo"


def test_exact_lookup_prefers_human(tm: TranslationMemory) -> None:
    tm.add(TMEntry("Hello", "Hola máquina", quality="machine"))
    tm.add(TMEntry("Hello", "Hola humana", quality="human"))
    found = tm.lookup_exact("Hello")
    assert found is not None
    assert found.target == "Hola humana"
    assert found.quality == "human"


def test_add_is_upsert_per_quality(tm: TranslationMemory) -> None:
    tm.add(TMEntry("Hello", "Hola 1", quality="machine"))
    tm.add(TMEntry("Hello", "Hola 2", quality="machine"))
    assert tm.count() == 1
    assert tm.lookup_exact("Hello").target == "Hola 2"


def test_fuzzy_lookup(tm: TranslationMemory) -> None:
    tm.add(TMEntry("The quick brown fox", "El rápido zorro marrón"))
    results = tm.lookup_fuzzy("The quick brown foz", threshold=0.8)
    assert results
    entry, ratio = results[0]
    assert entry.target == "El rápido zorro marrón"
    assert 0.8 <= ratio < 1.0


def test_fuzzy_prefilter_by_length(
    tm: TranslationMemory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tm.add(TMEntry("a" * 200, "larga"))

    class AlwaysEqual:
        def __init__(self, *args: object) -> None:
            pass

        def set_seq2(self, value: str) -> None:
            pass

        def set_seq1(self, value: str) -> None:
            pass

        def real_quick_ratio(self) -> float:
            return 1.0

        def quick_ratio(self) -> float:
            return 1.0

        def ratio(self) -> float:
            return 1.0

    # Si no existiera el prefiltro por longitud, el falso comparador
    # devolvería una coincidencia perfecta para una entrada de 200 caracteres.
    monkeypatch.setattr(tm_module, "SequenceMatcher", AlwaysEqual)
    assert tm.lookup_fuzzy("a", threshold=0.1) == []


def test_fuzzy_prefers_human_on_same_source(tm: TranslationMemory) -> None:
    tm.add(TMEntry("Hello world", "Hola máquina", quality="machine"))
    tm.add(TMEntry("Hello world", "Hola humana", quality="human"))
    results = tm.lookup_fuzzy("Hello word", threshold=0.8)
    assert results[0][0].quality == "human"


def test_invalid_threshold(tm: TranslationMemory) -> None:
    with pytest.raises(TranslationMemoryError):
        tm.lookup_fuzzy("Hello", threshold=1.5)


def test_csv_roundtrip(tmp_path: Path) -> None:
    first = TranslationMemory(tmp_path / "one.sqlite")
    first.add(TMEntry("Hello", "Hola", project="demo"))
    first.add(
        TMEntry("Bye", "Adiós", quality="human", project="demo")
    )
    csv_path = tmp_path / "tm.csv"
    assert first.export_csv(csv_path) == 2
    first.close()

    second = TranslationMemory(tmp_path / "two.sqlite")
    assert second.import_csv(csv_path) == 2
    assert second.lookup_exact("Hello").target == "Hola"
    assert second.lookup_exact("Bye").quality == "human"
    second.close()


def test_tmx_roundtrip(tmp_path: Path) -> None:
    first = TranslationMemory(tmp_path / "one.sqlite")
    first.add(TMEntry("Hello", "Hola", quality="human"))
    tmx_path = tmp_path / "tm.tmx"
    assert first.export_tmx(tmx_path) == 1
    first.close()

    second = TranslationMemory(tmp_path / "two.sqlite")
    assert second.import_tmx(tmx_path) == 1
    entry = second.lookup_exact("Hello")
    assert entry is not None
    assert entry.target == "Hola"
    assert entry.quality == "human"
    second.close()


def test_invalid_csv_header(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    path.write_text("foo,bar\nHello,Hola\n", encoding="utf-8")
    memory = TranslationMemory(tmp_path / "tm.sqlite")
    with pytest.raises(TranslationMemoryError, match="columnas"):
        memory.import_csv(path)
    memory.close()


def test_minimal_csv_is_accepted(tmp_path: Path) -> None:
    path = tmp_path / "minimal.csv"
    path.write_text("source,target\nHello,Hola\n", encoding="utf-8")
    memory = TranslationMemory(tmp_path / "tm.sqlite")
    assert memory.import_csv(path) == 1
    entry = memory.lookup_exact("Hello")
    assert entry is not None
    assert entry.src_lang == "en"
    assert entry.tgt_lang == "es"
    memory.close()


def test_old_schema_migration_is_idempotent(tmp_path: Path) -> None:
    import sqlite3

    db = tmp_path / "old.sqlite"
    connection = sqlite3.connect(db)
    connection.execute(
        """
        CREATE TABLE entries (
            src_lang TEXT NOT NULL, tgt_lang TEXT NOT NULL,
            source_norm TEXT NOT NULL, source TEXT NOT NULL,
            target TEXT NOT NULL, quality TEXT NOT NULL,
            created_at TEXT NOT NULL, project TEXT
        )
        """
    )
    connection.execute(
        "INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        ("en", "es", "hello world", "Hello world", "Hola mundo", "machine", "x", None),
    )
    connection.commit()
    connection.close()

    first = TranslationMemory(db)
    columns = {
        row["name"] for row in first._conn.execute("PRAGMA table_info(entries)")
    }
    assert "length" in columns
    assert first._conn.execute("SELECT length FROM entries").fetchone()[0] == 11
    first.close()

    second = TranslationMemory(db)
    try:
        assert second.journal_mode == "wal"
        assert second._conn.execute("SELECT length FROM entries").fetchone()[0] == 11
        indexes = {
            row["name"] for row in second._conn.execute(
                "PRAGMA index_list(entries)"
            )
        }
        assert "idx_entries_length" in indexes
        assert "idx_entries_unique" in indexes
    finally:
        second.close()
