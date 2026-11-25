"""Tope de candidatos en la búsqueda fuzzy de la TM."""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from linguaforge.core import translation_memory as tm_module
from linguaforge.core.errors import TranslationMemoryError
from linguaforge.core.translation_memory import TMEntry, TranslationMemory


def _memory(tmp_path: Path, count: int = 60) -> TranslationMemory:
    memory = TranslationMemory(tmp_path / "tm.sqlite")
    for index in range(count):
        source = f"vault door light shadow {index:03d}"
        memory._insert(
            TMEntry(source=source, target=f"ES {index}", quality="machine")
        )
    memory._require_conn().commit()
    return memory


class _CountingMatcher(tm_module.SequenceMatcher):
    ratio_calls = 0

    def ratio(self) -> float:
        type(self).ratio_calls += 1
        return super().ratio()


def test_cap_limits_evaluated_candidates(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    memory = _memory(tmp_path)
    original = tm_module.SequenceMatcher
    monkeypatch.setattr(tm_module, "SequenceMatcher", _CountingMatcher)
    try:
        _CountingMatcher.ratio_calls = 0
        results = memory.lookup_fuzzy(
            "vault door light shadow 999",
            max_candidates=5,
        )
        assert _CountingMatcher.ratio_calls <= 5
        assert results
    finally:
        monkeypatch.setattr(tm_module, "SequenceMatcher", original)
        memory.close()


def test_cap_is_deterministic_and_finds_exact_length(
    tmp_path: Path,
) -> None:
    memory = _memory(tmp_path)
    try:
        target = "exactly two words"
        memory._insert(
            TMEntry(source=target, target="ES exact", quality="human")
        )
        memory._require_conn().commit()
        first = memory.lookup_fuzzy(target, max_candidates=1)
        second = memory.lookup_fuzzy(target, max_candidates=1)
        assert [(entry.target, ratio) for entry, ratio in first] == [
            (entry.target, ratio) for entry, ratio in second
        ]
        assert any(entry.source == target for entry, _ in first)
    finally:
        memory.close()


def test_zero_cap_matches_unlimited(tmp_path: Path) -> None:
    memory = _memory(tmp_path)
    try:
        query = "vault door light shadow 012"
        unlimited = memory.lookup_fuzzy(query)
        zero = memory.lookup_fuzzy(query, max_candidates=0)
        assert [(entry.target, ratio) for entry, ratio in zero] == [
            (entry.target, ratio) for entry, ratio in unlimited
        ]
    finally:
        memory.close()


def test_cap_logs_debug(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    memory = _memory(tmp_path)
    try:
        with caplog.at_level(
            logging.DEBUG,
            logger="linguaforge.core.translation_memory",
        ):
            memory.lookup_fuzzy(
                "vault door light shadow 001",
                max_candidates=2,
            )
        assert any("descartados" in message for message in caplog.messages)
    finally:
        memory.close()


def test_negative_cap_is_rejected(tmp_path: Path) -> None:
    memory = _memory(tmp_path)
    try:
        with pytest.raises(TranslationMemoryError, match="max_candidates"):
            memory.lookup_fuzzy("vault", max_candidates=-1)
    finally:
        memory.close()
