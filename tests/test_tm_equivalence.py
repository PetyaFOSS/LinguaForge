"""Equivalencia de la TM fuzzy optimizada frente a una referencia ingenua."""

from __future__ import annotations

import math
import random
from difflib import SequenceMatcher
from pathlib import Path

import pytest

from linguaforge.core.translation_memory import (
    TMEntry,
    TranslationMemory,
    _normalize,
)

WORDS = [
    "vault", "door", "light", "shadow", "player", "friend", "silent",
    "morning", "evening", "garden", "letter", "station", "silver", "quiet",
    "harbor", "window", "story", "memory", "danger", "promise",
]
OTHER = [
    "rocket", "engine", "orbit", "signal", "matrix", "circuit", "plastic",
    "yellow", "orange", "purple", "mountain", "ocean", "ticket", "coffee",
    "folder", "battery", "camera", "planet", "theory", "puzzle",
]


def _sentence(rng: random.Random, words: list[str], low: int, high: int) -> str:
    target = rng.randint(low, high)
    parts: list[str] = []
    length = 0
    while length < target:
        word = rng.choice(words)
        parts.append(word)
        length += len(word) + 1
    return " ".join(parts)


def _reference(
    entries: list[TMEntry],
    text: str,
    threshold: float,
) -> list[tuple[TMEntry, float]]:
    normalized = _normalize(text)
    minimum = int(len(normalized) * 0.7)
    maximum = math.ceil(len(normalized) * 1.3)
    best: dict[str, tuple[TMEntry, float]] = {}
    for entry in entries:
        source = _normalize(entry.source)
        if not minimum <= len(source) <= maximum:
            continue
        ratio = SequenceMatcher(None, normalized, source).ratio()
        if ratio < threshold:
            continue
        current = best.get(source)
        if current is None:
            best[source] = (entry, ratio)
            continue
        candidate_rank = (
            0 if entry.quality == "human" else 1,
            -ratio,
        )
        current_rank = (
            0 if current[0].quality == "human" else 1,
            -current[1],
        )
        if candidate_rank < current_rank:
            best[source] = (entry, ratio)
    return sorted(
        best.values(),
        key=lambda pair: (
            -pair[1],
            0 if pair[0].quality == "human" else 1,
            pair[0].source,
        ),
    )


def _signature(entry: TMEntry) -> tuple[str, str, str, str, str]:
    return (
        entry.source,
        entry.target,
        entry.quality,
        entry.src_lang,
        entry.tgt_lang,
    )


@pytest.fixture
def memory(tmp_path: Path) -> TranslationMemory:
    rng = random.Random(42)
    entries: list[TMEntry] = []
    for index in range(1900):
        source = _sentence(rng, WORDS, 20, 200) + f" {index}"
        entries.append(
            TMEntry(source=source, target=f"ES {index}", quality="machine")
        )
    for index in range(100):
        entries.append(
            TMEntry(
                source=entries[index * 17].source,
                target=f"HUMAN {index}",
                quality="human",
            )
        )

    tm = TranslationMemory(tmp_path / "tm.sqlite")
    for entry in entries:
        tm._insert(entry)
    tm._require_conn().commit()
    try:
        yield tm
    finally:
        tm.close()


def _queries(entries: list[TMEntry]) -> list[str]:
    rng = random.Random(42)
    near = [entry.source[:-1] + "Q" for entry in entries[::19][:100]]
    unrelated = [
        _sentence(rng, OTHER, 20, 200) + f" unrelated {index}"
        for index in range(100)
    ]
    return near + unrelated


def test_lookup_fuzzy_matches_naive_reference(memory: TranslationMemory) -> None:
    entries = [memory._row_to_entry(row) for row in memory._require_conn().execute(
        "SELECT * FROM entries"
    ).fetchall()]
    queries = _queries(entries)
    assert len(queries) == 200

    for query in queries:
        expected = _reference(entries, query, 0.8)
        actual = memory.lookup_fuzzy(query, threshold=0.8)
        assert [_signature(entry) for entry, _ in actual] == [
            _signature(entry) for entry, _ in expected
        ]
        assert [ratio for _, ratio in actual] == pytest.approx(
            [ratio for _, ratio in expected]
        )


def test_wal_and_quick_ratio_upper_bound(memory: TranslationMemory) -> None:
    assert memory.journal_mode == "wal"
    rng = random.Random(7)
    for _ in range(100):
        left = _sentence(rng, WORDS, 20, 120)
        right = left[:-1] + "Z" if rng.random() < 0.5 else _sentence(
            rng, OTHER, 20, 120
        )
        matcher = SequenceMatcher(None, left, right)
        ratio = matcher.ratio()
        assert matcher.real_quick_ratio() >= ratio
        assert matcher.quick_ratio() >= ratio
