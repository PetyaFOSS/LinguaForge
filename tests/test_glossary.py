"""Glosario: semilla empaquetada, formatos y reglas de coincidencia."""

from __future__ import annotations

from pathlib import Path

import pytest

from linguaforge.core.errors import GlossaryError
from linguaforge.core.glossary import (
    Glossary,
    GlossaryEntry,
    load_seed_glossary,
)

EXPECTED_SEED = {
    "lol": "jaja",
    "afk": "ausente",
    "brb": "ahora vuelvo",
    "omg": "¡Dios mío!",
    "btw": "por cierto",
    "idk": "ni idea",
}


def test_seed_glossary_via_importlib_resources() -> None:
    glossary = load_seed_glossary()
    assert len(glossary) == 6
    assert {entry.source: entry.target for entry in glossary} == EXPECTED_SEED
    assert all(entry.type == "slang" for entry in glossary)


def test_csv_roundtrip(tmp_path: Path) -> None:
    glossary = Glossary(
        [
            GlossaryEntry("cat", "gato", note="animal"),
            GlossaryEntry("ACME", "ACME", type="dnt", case_sensitive=True),
        ]
    )
    path = tmp_path / "glossary.csv"
    glossary.save(path)
    loaded = Glossary.load(path)
    assert loaded.entries == glossary.entries


def test_json_roundtrip_accepts_list_and_wrapper(tmp_path: Path) -> None:
    glossary = Glossary([GlossaryEntry("cat", "gato", priority=3)])
    path = tmp_path / "glossary.json"
    glossary.save(path)
    assert Glossary.load(path).entries == glossary.entries

    raw_list = '[{"source": "dog", "target": "perro"}]'
    assert Glossary.from_json_text(raw_list).entries == [
        GlossaryEntry("dog", "perro")
    ]


def test_tbx_roundtrip(tmp_path: Path) -> None:
    glossary = Glossary(
        [
            GlossaryEntry(
                "cat",
                "gato",
                type="term",
                case_sensitive=True,
                whole_word=True,
                priority=7,
                note="animal doméstico",
            )
        ]
    )
    path = tmp_path / "glossary.tbx"
    glossary.save(path)
    loaded = Glossary.load(path)
    assert loaded.entries == glossary.entries


def test_csv_header_is_strict() -> None:
    with pytest.raises(GlossaryError, match="cabecera"):
        Glossary.from_csv_text("source,target\ncat,gato\n")


def test_dnt_target_is_source() -> None:
    entry = GlossaryEntry("ACME", "otra cosa", type="dnt")
    assert entry.target == "ACME"


def test_collision_priority_wins_even_in_phrase() -> None:
    glossary = Glossary(
        [
            GlossaryEntry("lol", "jaja", priority=1),
            GlossaryEntry("lol", "risa", priority=9),
        ]
    )
    assert glossary.lookup_exact(" lol ").target == "risa"
    matches = glossary.matches("dijo lol")
    assert [entry.target for _, _, entry in matches] == ["risa"]


def test_collision_tie_prefers_longer_source() -> None:
    glossary = Glossary(
        [
            GlossaryEntry("color", "color"),
            GlossaryEntry("color rojo", "rojo"),
        ]
    )
    matches = glossary.matches("un color rojo vivo")
    assert [(start, end) for start, end, _ in matches] == [(3, 13)]
    assert matches[0][2].source == "color rojo"


def test_whole_word_and_case_sensitive() -> None:
    glossary = Glossary(
        [GlossaryEntry("cat", "gato", whole_word=True)],
    )
    assert glossary.matches("concatenate") == []
    assert len(glossary.matches("a cat.")) == 1

    exact = Glossary([GlossaryEntry("LOL", "jaja", case_sensitive=True)])
    assert exact.lookup_exact("lol") is None
    assert exact.lookup_exact("LOL").target == "jaja"


def test_nested_collision_prefers_higher_priority() -> None:
    glossary = Glossary(
        [
            GlossaryEntry("new york", "Nueva York", priority=1),
            GlossaryEntry("york", "York", priority=9),
        ]
    )
    matches = glossary.matches("new york")
    assert [(start, end) for start, end, _ in matches] == [(4, 8)]
    assert matches[0][2].target == "York"
