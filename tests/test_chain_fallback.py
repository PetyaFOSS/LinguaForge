"""Respaldo por segmentos para proveedores automáticos."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from linguaforge.core.glossary import Glossary, GlossaryEntry
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.core.provider_chain import ProviderChain
from linguaforge.providers.base import TranslationProvider


class SegmentProvider(TranslationProvider):
    """Proveedor falso: falla en frase completa y traduce tramos por mapa."""

    id = "fake_seg"

    def __init__(
        self,
        full: Callable[[TranslationUnit], ProviderResult],
        segment_map: dict[str, str] | None = None,
        segment_error: bool = False,
        supports_glossary: bool = False,
    ) -> None:
        super().__init__({})
        self.supports_glossary = supports_glossary
        self.full = full
        self.segment_map = segment_map or {}
        self.segment_error = segment_error
        self.seen: list[tuple[str, str]] = []

    def is_available(self) -> tuple[bool, str]:
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        return True

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        results: list[ProviderResult] = []
        for unit in units:
            if "#seg" in unit.id:
                self.seen.append(("seg", unit.source))
                if self.segment_error:
                    results.append(
                        ProviderResult(
                            unit.id,
                            None,
                            0.0,
                            error="fallo de tramo",
                        )
                    )
                else:
                    text = self.segment_map.get(
                        unit.source,
                        f"ES:{unit.source}",
                    )
                    results.append(
                        ProviderResult(
                            unit.id,
                            text,
                            0.5,
                            final=True,
                            status=UnitStatus.MT,
                        )
                    )
            else:
                self.seen.append(("full", unit.source))
                results.append(self.full(unit))
        return results


def _unit(unit_id: str = "u1", source: str = "Hello {b}world{/b}") -> TranslationUnit:
    return TranslationUnit(id=unit_id, source=source)


def _corrupt(unit: TranslationUnit) -> ProviderResult:
    return ProviderResult(unit.id, "Hola", 1.0, final=True, status=UnitStatus.MT)


def test_broken_token_falls_back_to_segments() -> None:
    provider = SegmentProvider(_corrupt)
    chain = ProviderChain([provider], order=["fake_seg"])
    unit = _unit(source="Hello {b}world{/b} [player]!")

    chain.translate([unit], "en", "es")

    assert unit.status is UnitStatus.MT
    assert unit.confidence == 0.4
    assert unit.notes == "traducción por segmentos"
    assert unit.target is not None
    assert unit.target.count("{b}") == 1
    assert unit.target.count("{/b}") == 1
    assert unit.target.count("[player]") == 1
    assert provider.seen[0] == ("full", "Hello XPH0XworldXPH1X XPH2X!")
    assert [source for kind, source in provider.seen if kind == "seg"] == [
        "Hello",
        "world",
    ]


def test_extra_bracket_is_detected_and_falls_back() -> None:
    def extra_bracket(unit: TranslationUnit) -> ProviderResult:
        return ProviderResult(
            unit.id,
            unit.source + "]",
            1.0,
            final=True,
            status=UnitStatus.MT,
        )

    provider = SegmentProvider(
        extra_bracket,
        segment_map={"Hello": "Hola", "world": "mundo"},
    )
    chain = ProviderChain([provider], order=["fake_seg"])
    unit = _unit(source="Hello {b}world{/b}")

    chain.translate([unit], "en", "es")

    assert unit.status is UnitStatus.MT
    assert unit.notes == "traducción por segmentos"
    assert unit.target == "Hola {b}mundo{/b}"


def test_segment_failure_keeps_placeholder_error() -> None:
    provider = SegmentProvider(_corrupt, segment_error=True)
    chain = ProviderChain([provider], order=["fake_seg"])
    unit = _unit()

    chain.translate([unit], "en", "es")

    assert unit.status is UnitStatus.ERROR
    assert unit.target == unit.source
    assert unit.notes == "placeholders alterados por fake_seg"
    assert provider.seen[0][0] == "full"
    assert any(kind == "seg" for kind, _ in provider.seen)


def test_punctuation_rules_both_directions() -> None:
    provider = SegmentProvider(
        _corrupt,
        segment_map={
            "Hello,": "Hola.",
            "Hello": "Hola.",
            "friend": "amigo",
        },
    )
    chain = ProviderChain([provider], order=["fake_seg"])
    comma_unit = _unit("u1", "Hello, {b}[player]{/b}!")
    period_unit = _unit("u2", "Hello {b}friend{/b}")

    chain.translate([comma_unit, period_unit], "en", "es")

    assert comma_unit.target == "Hola, {b}[player]{/b}!"
    assert period_unit.target == "Hola {b}amigo{/b}"


def test_punctuation_only_segments_are_not_sent() -> None:
    provider = SegmentProvider(
        _corrupt,
        segment_map={"Hi": "Hola"},
    )
    chain = ProviderChain([provider], order=["fake_seg"])
    unit = _unit(source="{b}Hi{/b}!!!")

    chain.translate([unit], "en", "es")

    assert unit.target == "{b}Hola{/b}!!!"
    assert [source for kind, source in provider.seen if kind == "seg"] == ["Hi"]


def test_glossary_term_adjacent_to_placeholder_is_fused() -> None:
    def echo(unit: TranslationUnit) -> ProviderResult:
        return ProviderResult(
            unit.id,
            unit.source,
            1.0,
            final=True,
            status=UnitStatus.MT,
        )

    provider = SegmentProvider(echo)
    glossary = Glossary([GlossaryEntry("lol", "jaja", type="slang")])
    chain = ProviderChain(
        [provider],
        order=["fake_seg"],
        glossary=glossary,
    )
    unit = _unit(source="lol{b} friend")

    chain.translate([unit], "en", "es")

    assert provider.seen == [("full", "XPH0X friend")]
    assert unit.target == "jaja{b} friend"


def test_mt_source_is_used_and_source_is_restored() -> None:
    unit = TranslationUnit(id="u1", source="Привет", mt_source="Hello")
    provider = SegmentProvider(
        lambda item: ProviderResult(
            item.id, f"ES:{item.source}", 1.0, final=True
        )
    )
    chain = ProviderChain([provider], order=[provider.id])
    result = chain.translate([unit], "en", "es")
    assert provider.seen == [("full", "Hello")]
    assert result[0].source == "Привет"
    assert result[0].target == "ES:Hello"
