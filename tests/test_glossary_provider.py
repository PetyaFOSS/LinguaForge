"""Proveedor de glosario: solo coincidencias exactas de la unidad completa."""

from __future__ import annotations

from linguaforge.core.glossary import Glossary, GlossaryEntry, load_seed_glossary
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.providers.glossary_provider import GlossaryProvider


def _unit(unit_id: str = "u1", source: str = "Hello") -> TranslationUnit:
    return TranslationUnit(id=unit_id, source=source)


def _provider(entries: list[GlossaryEntry]) -> GlossaryProvider:
    return GlossaryProvider({}, Glossary(entries))


def test_exact_match_is_final() -> None:
    provider = _provider([GlossaryEntry("Hello", "Hola")])
    results = provider.translate_batch([_unit()], "en", "es")

    assert len(results) == 1
    result = results[0]
    assert result.unit_id == "u1"
    assert result.text == "Hola"
    assert result.confidence == 1.0
    assert result.final is True
    assert result.status is UnitStatus.GLOSSARY


def test_strip_is_applied() -> None:
    provider = _provider([GlossaryEntry("Hello", "Hola")])
    results = provider.translate_batch([_unit(source="  Hello  ")], "en", "es")

    assert results[0].text == "Hola"


def test_case_sensitive_entry_does_not_match_other_case() -> None:
    provider = _provider(
        [GlossaryEntry("LOL", "jaja", case_sensitive=True)]
    )
    assert provider.translate_batch([_unit(source="lol")], "en", "es") == []
    assert provider.translate_batch([_unit(source="LOL")], "en", "es")[0].text == "jaja"


def test_case_insensitive_entry_matches_any_case() -> None:
    provider = _provider([GlossaryEntry("bye", "adiós")])
    assert provider.translate_batch([_unit(source="BYE")], "en", "es")[0].text == "adiós"


def test_no_exact_match_returns_nothing() -> None:
    provider = _provider([GlossaryEntry("Hello", "Hola")])
    assert provider.translate_batch([_unit(source="Say hello now")], "en", "es") == []


def test_dnt_returns_source() -> None:
    provider = _provider([GlossaryEntry("ACME", "ignored", type="dnt")])
    results = provider.translate_batch([_unit(source="ACME")], "en", "es")

    assert results[0].text == "ACME"
    assert results[0].status is UnitStatus.GLOSSARY


def test_phrase_containing_a_term_is_not_translated_by_glossary() -> None:
    provider = _provider([GlossaryEntry("cat", "gato")])
    assert provider.translate_batch([_unit(source="a cat sleeps")], "en", "es") == []


def test_seed_glossary_lol() -> None:
    provider = GlossaryProvider({}, load_seed_glossary())
    results = provider.translate_batch([_unit(source="lol")], "en", "es")

    assert results[0].text == "jaja"
    assert results[0].status is UnitStatus.GLOSSARY


def test_priority_wins_on_duplicate_sources() -> None:
    provider = _provider(
        [
            GlossaryEntry("lol", "jaja", priority=1),
            GlossaryEntry("lol", "risa", priority=10),
        ]
    )
    assert provider.translate_batch([_unit(source="lol")], "en", "es")[0].text == "risa"
