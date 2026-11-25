"""Benchmark realista tipo S3, con y sin tope de candidatos."""

from __future__ import annotations

import random
import time
from pathlib import Path

import pytest

from linguaforge.core.translation_memory import TMEntry, TranslationMemory

NAMES = [f"Name{i}" for i in range(100)]
OBJECTS = [f"object{i}" for i in range(100)]
PLACES = [f"place{i}" for i in range(30)]
WORDS = [
    "the", "a", "you", "I", "we", "they", "where", "when", "why", "how",
    "did", "do", "does", "will", "can", "could", "should", "would", "is",
    "are", "was", "were", "have", "has", "had", "find", "take", "give",
    "leave", "wait", "open", "close", "remember", "forget", "believe",
    "hope", "fear", "love", "help", "follow", "hide", "search", "return",
    "old", "new", "quiet", "loud", "dark", "bright", "cold", "warm",
    "strange", "familiar", "broken", "hidden", "secret", "gentle",
    "dangerous", "beautiful", "terrible", "simple", "final", "first",
    "last", "lonely", "happy", "sad", "angry", "calm", "morning",
    "evening", "night", "door", "window", "room", "street", "train",
    "ship", "road", "city", "village", "house", "fire", "rain", "snow",
    "storm", "wind", "sun", "moon", "star", "sky", "sea", "river",
    "hill", "field", "tree", "bird", "friend", "family", "voice",
    "sound", "music", "silence", "dream", "memory", "promise", "danger",
    "truth", "lie", "story", "question", "answer",
]
# Vocabulario de ~800 formas (base + flexiones sintéticas).
for word in list(WORDS):
    WORDS.extend([word + "s", word + "ed", word + "ing"])
WORDS = sorted(set(WORDS))[:800]
TEMPLATES = [
    "Where did you put the {obj}?",
    "I don't think {name} will come.",
    "{name}, did you hear that sound?",
    "We need to find the {obj} before dawn.",
    "The {obj} is hidden beneath the {place}.",
    "Do you remember what {name} said about the {obj}?",
    "I saw {name} near the {place} last night.",
    "If you open the {obj}, everything will change.",
    "Please tell {name} that I am waiting.",
    "The {adj} {obj} belongs to {name}.",
    "We should leave before the {adj} {word} arrives.",
    "Nobody knows where the {obj} came from.",
    "Are you sure this is the right {obj}?",
    "I can't believe {name} took the {obj}.",
    "Wait for me by the {place}.",
    "What happened to the {adj} {obj}?",
]
LONG = [
    "I was walking toward the {place} when I saw {name}, and the {adj} "
    "{obj} fell from my hands.",
    "If {name} does not return before the night ends, we will have to "
    "leave without the {obj}.",
    "She told me that the {obj} was hidden in the {place}, but I could "
    "not find it before the morning.",
]
INTERJECTIONS = [
    "Absolutely unbelievable!",
    "Wait, what did you say?",
    "Oh no, not again!",
    "This is completely impossible.",
    "Please, tell me the truth.",
    "I cannot believe this.",
    "What a terrible mistake.",
    "Everything is going wrong.",
    "You have to be kidding.",
    "Not now, not ever.",
]
OTHER = [f"other{i}" for i in range(200)]


def _fit(text: str, rng: random.Random) -> str:
    text = " ".join(text.split())
    while len(text) < 20:
        text = f"{text} {rng.choice(WORDS)}"
    return text[:200]


def _entries(rng: random.Random, count: int) -> list[str]:
    entries: list[str] = []
    for _ in range(count):
        roll = rng.random()
        if roll < 0.10:
            template = rng.choice(LONG)
        elif roll < 0.20:
            entries.append(_fit(rng.choice(INTERJECTIONS), rng))
            continue
        else:
            template = rng.choice(TEMPLATES)
        entries.append(
            _fit(
                template.format(
                    name=rng.choice(NAMES),
                    obj=rng.choice(OBJECTS),
                    place=rng.choice(PLACES),
                    word=rng.choice(WORDS),
                    adj=rng.choice(WORDS),
                ),
                rng,
            )
        )
    return entries


def _queries(rng: random.Random, entries: list[str]) -> list[str]:
    queries: list[str] = []
    for index in range(100):
        klass = index % 3
        if klass == 2:
            text = f"{rng.choice(INTERJECTIONS)} {rng.choice(OTHER)}"
            queries.append(_fit(text, rng))
            continue
        tokens = rng.choice(entries).split()
        if klass == 0:
            position = rng.randrange(len(tokens))
            tokens[position] = rng.choice(WORDS)
        else:
            count = max(1, round(len(tokens) * rng.uniform(0.2, 0.3)))
            for position in rng.sample(range(len(tokens)), count):
                tokens[position] = rng.choice(WORDS)
        queries.append(_fit(" ".join(tokens), rng))
    return queries


def _measure(
    memory: TranslationMemory,
    queries: list[str],
    max_candidates: int | None,
) -> tuple[float, float]:
    memory.lookup_fuzzy(queries[0], 0.85, max_candidates=max_candidates)
    started = time.perf_counter()
    for query in queries:
        memory.lookup_fuzzy(query, 0.85, max_candidates=max_candidates)
    elapsed = time.perf_counter() - started
    return elapsed, elapsed / len(queries) * 1000


@pytest.mark.benchmark
def test_tm_fuzzy_realistic_benchmark(tmp_path: Path) -> None:
    rng = random.Random(42)
    entries = _entries(rng, 20_000)
    queries = _queries(rng, entries)
    memory = TranslationMemory(tmp_path / "tm.sqlite")
    try:
        for index, source in enumerate(entries):
            memory._insert(
                TMEntry(source=source, target=f"ES {index}", quality="machine")
            )
        memory._require_conn().commit()

        capped_total, capped_mean = _measure(memory, queries, 2000)
        uncapped_total, uncapped_mean = _measure(memory, queries, 0)
        print(
            f"TM benchmark S3: con tope 2000: "
            f"{capped_total:.3f}s, {capped_mean:.2f} ms/consulta; "
            f"sin tope: {uncapped_total:.3f}s, "
            f"{uncapped_mean:.2f} ms/consulta"
        )
        assert capped_mean < 50
    finally:
        memory.close()
