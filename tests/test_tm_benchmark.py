"""Benchmark de consultas fuzzy de la TM (solo con --run-benchmark)."""

from __future__ import annotations

import random
import time
from pathlib import Path

import pytest

from linguaforge.core.translation_memory import TranslationMemory

WORDS = [
    "vault", "door", "light", "shadow", "player", "friend", "silent",
    "morning", "evening", "garden", "letter", "station", "silver", "quiet",
    "harbor", "window", "story", "memory", "danger", "promise",
]


def _make_sentence(rng: random.Random, target_length: int) -> str:
    parts: list[str] = []
    length = 0
    while length < target_length:
        word = rng.choice(WORDS)
        parts.append(word)
        length += len(word) + 1
    return " ".join(parts).strip()


@pytest.mark.benchmark
def test_tm_fuzzy_benchmark(tmp_path: Path) -> None:
    rng = random.Random(42)
    csv_path = tmp_path / "tm.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        handle.write("src_lang,tgt_lang,source,target,quality,project\n")
        for index in range(50_000):
            length = rng.randint(20, 200)
            source = f"{_make_sentence(rng, length)} {index}"
            handle.write(f"en,es,{source},ES {index},machine,bench\n")

    memory = TranslationMemory(tmp_path / "tm.sqlite")
    try:
        assert memory.import_csv(csv_path) == 50_000
        sources = [
            f"{_make_sentence(rng, rng.randint(20, 200))} {index}"
            for index in range(100)
        ]
        started = time.perf_counter()
        for source in sources:
            query = source[:-1] + "x"
            memory.lookup_fuzzy(query, threshold=0.8)
        elapsed = time.perf_counter() - started
        average = elapsed / len(sources)
        print(
            f"TM benchmark: {len(sources)} consultas en {elapsed:.3f}s "
            f"({average * 1000:.2f} ms/consulta)"
        )
    finally:
        memory.close()
