"""Semántica de la cadena de proveedores (sección 7)."""

from __future__ import annotations

import threading
from collections.abc import Callable

import pytest

from linguaforge.core.glossary import Glossary, GlossaryEntry
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.core.provider_chain import ProviderChain, default_provider_order
from linguaforge.providers.base import TranslationProvider


class ScriptedProvider(TranslationProvider):
    """Proveedor falso con comportamiento configurable y llamadas grabadas."""

    id = "scripted"

    def __init__(
        self,
        provider_id: str = "scripted",
        *,
        behavior: Callable[[TranslationUnit], ProviderResult] | None = None,
        available: bool = True,
        reason: str = "",
        supported: bool = True,
        requires_network: bool = False,
        supports_glossary: bool = False,
    ) -> None:
        super().__init__({})
        self.id = provider_id
        self.requires_network = requires_network
        self.supports_glossary = supports_glossary
        self._available = available
        self._reason = reason
        self._supported = supported
        self.behavior = behavior or (
            lambda unit: ProviderResult(unit.id, f"T[{unit.source}]", 0.5)
        )
        self.calls: list[list[str]] = []
        self.threads: list[int] = []

    def is_available(self) -> tuple[bool, str]:
        return self._available, self._reason

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        return self._supported

    def translate_batch(
        self,
        units,
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        self.threads.append(threading.get_ident())
        self.calls.append([unit.source for unit in units])
        return [self.behavior(unit) for unit in units]


def _unit(unit_id: str = "u1", source: str = "Hello") -> TranslationUnit:
    return TranslationUnit(id=unit_id, source=source)


def test_default_order() -> None:
    assert default_provider_order() == ["glossary", "tm", "argos", "manual"]


def test_final_provider_stops_chain() -> None:
    glossary_provider = ScriptedProvider(
        "glossary",
        behavior=lambda unit: ProviderResult(
            unit.id, "Hola", 1.0, final=True, status=UnitStatus.GLOSSARY
        ),
    )
    later = ScriptedProvider("tm")
    chain = ProviderChain(
        [glossary_provider, later],
        order=["glossary", "tm"],
    )
    unit = _unit()
    chain.translate([unit], "en", "es")

    assert unit.target == "Hola"
    assert unit.status is UnitStatus.GLOSSARY
    assert later.calls == []


def test_exception_falls_back_to_next_provider() -> None:
    def explode(unit: TranslationUnit) -> ProviderResult:
        raise RuntimeError("boom")

    broken = ScriptedProvider("argos", behavior=explode)
    fallback = ScriptedProvider("tm", behavior=lambda unit: ProviderResult(unit.id, "Hola", 1.0))
    chain = ProviderChain([broken, fallback], order=["argos", "tm"])
    unit = _unit()

    chain.translate([unit], "en", "es")

    assert unit.target == "Hola"
    assert unit.status is UnitStatus.MT
    assert len(broken.calls) == 1
    assert any("argos: error: boom" in warning for warning in chain.warnings)


def test_unavailable_and_unsupported_are_skipped() -> None:
    unavailable = ScriptedProvider(
        "argos",
        available=False,
        reason="paquete no instalado",
    )
    unsupported = ScriptedProvider("apertium", supported=False)
    fallback = ScriptedProvider("tm")
    chain = ProviderChain(
        [unavailable, unsupported, fallback],
        order=["argos", "apertium", "tm"],
    )
    unit = _unit()

    chain.translate([unit], "en", "es")

    assert unit.target == "T[Hello]"
    assert any("no disponible: paquete no instalado" in w for w in chain.warnings)
    assert any("no soporta en->es" in w for w in chain.warnings)


def test_fuzzy_suggestion_kept_when_nothing_else_translates() -> None:
    fuzzy = ScriptedProvider(
        "tm",
        behavior=lambda unit: ProviderResult(
            unit.id,
            "Hola aproximada",
            0.9,
            final=False,
            status=UnitStatus.TM_FUZZY,
        ),
    )
    chain = ProviderChain([fuzzy], order=["tm"])
    unit = _unit()

    chain.translate([unit], "en", "es")

    assert unit.target == "Hola aproximada"
    assert unit.status is UnitStatus.TM_FUZZY
    assert unit.confidence == 0.9


def test_fuzzy_is_overwritten_by_later_machine_translation() -> None:
    fuzzy = ScriptedProvider(
        "tm",
        behavior=lambda unit: ProviderResult(
            unit.id,
            "Hola aproximada",
            0.9,
            final=False,
            status=UnitStatus.TM_FUZZY,
        ),
    )
    machine = ScriptedProvider(
        "argos",
        behavior=lambda unit: ProviderResult(unit.id, "Hola máquina", 0.7),
    )
    chain = ProviderChain([fuzzy, machine], order=["tm", "argos"])
    unit = _unit()

    chain.translate([unit], "en", "es")

    assert unit.target == "Hola máquina"
    assert unit.status is UnitStatus.MT


def test_placeholders_are_masked_and_restored() -> None:
    echo = ScriptedProvider(
        "argos",
        behavior=lambda unit: ProviderResult(unit.id, unit.source, 1.0),
    )
    chain = ProviderChain([echo], order=["argos"])
    unit = _unit(source="Hello {b}world{/b}")

    chain.translate([unit], "en", "es")

    assert echo.calls[0][0] == "Hello XPH0XworldXPH1X"
    assert unit.target == "Hello {b}world{/b}"


def test_reordered_placeholders_are_valid() -> None:
    reorder = ScriptedProvider(
        "argos",
        behavior=lambda unit: ProviderResult(unit.id, "XPH1X hola XPH0X", 1.0),
    )
    chain = ProviderChain([reorder], order=["argos"])
    unit = _unit(source="{b}hi{/b}")

    chain.translate([unit], "en", "es")

    assert unit.target == "{/b} hola {b}"


def test_lost_placeholder_does_not_retry_and_uses_segment_fallback() -> None:
    drop = ScriptedProvider(
        "argos",
        behavior=lambda unit: ProviderResult(unit.id, "Hola mundo", 1.0),
    )
    chain = ProviderChain([drop], order=["argos"])
    unit = _unit(source="Hello {b}world{/b}")

    chain.translate([unit], "en", "es")

    assert len(drop.calls) == 2
    assert drop.calls[0] == ["Hello XPH0XworldXPH1X"]
    assert drop.calls[1] == ["Hello", "world"]
    assert unit.status is UnitStatus.MT
    assert unit.confidence == 0.4
    assert unit.notes == "traducción por segmentos"
    assert unit.target == "Hola mundo {b}Hola mundo{/b}"


def test_glossary_terms_are_protected_for_providers_without_support() -> None:
    echo = ScriptedProvider(
        "argos",
        behavior=lambda unit: ProviderResult(unit.id, unit.source, 1.0),
        supports_glossary=False,
    )
    glossary = Glossary([GlossaryEntry("lol", "jaja", type="slang")])
    chain = ProviderChain([echo], order=["argos"], glossary=glossary)
    unit = _unit(source="lol friend")

    chain.translate([unit], "en", "es")

    assert echo.calls[0][0] == "XPH0X friend"
    assert unit.target == "jaja friend"


def test_glossary_supporting_provider_sees_original_text() -> None:
    echo = ScriptedProvider(
        "argos",
        behavior=lambda unit: ProviderResult(unit.id, unit.source, 1.0),
        supports_glossary=True,
    )
    glossary = Glossary([GlossaryEntry("lol", "jaja", type="slang")])
    chain = ProviderChain([echo], order=["argos"], glossary=glossary)
    unit = _unit(source="lol friend")

    chain.translate([unit], "en", "es")

    assert echo.calls[0][0] == "lol friend"


def test_network_provider_retries_three_times_with_backoff() -> None:
    attempts: list[int] = []
    sleeps: list[float] = []

    def flaky(unit: TranslationUnit) -> ProviderResult:
        attempts.append(1)
        if len(attempts) < 3:
            raise RuntimeError("red caída")
        return ProviderResult(unit.id, "Hola", 0.9)

    provider = ScriptedProvider(
        "argos",
        behavior=flaky,
        requires_network=True,
    )
    chain = ProviderChain([provider], order=["argos"], sleep=sleeps.append)
    unit = _unit()

    chain.translate([unit], "en", "es")

    assert len(attempts) == 3
    assert sleeps == [1.0, 2.0]
    assert unit.target == "Hola"


def test_checkpoint_per_batch_and_main_thread() -> None:
    provider = ScriptedProvider("argos")
    chain = ProviderChain([provider], order=["argos"], batch_size=32)
    units = [_unit(f"u{index}", f"text {index}") for index in range(65)]
    checkpoints: list[tuple[int, int, int]] = []
    main_thread = threading.get_ident()

    chain.translate(
        units,
        "en",
        "es",
        checkpoint=lambda all_units, number: checkpoints.append(
            (threading.get_ident(), number, len(all_units))
        ),
    )

    assert [number for _, number, _ in checkpoints] == [1, 2, 3]
    assert all(length == 65 for _, _, length in checkpoints)
    assert all(thread == main_thread for thread, _, _ in checkpoints)
    assert [len(call) for call in provider.calls] == [32, 32, 1]


def test_translate_is_idempotent_and_force_retranslates() -> None:
    provider = ScriptedProvider(
        "argos",
        behavior=lambda unit: ProviderResult(unit.id, "Nuevo", 0.9),
    )
    chain = ProviderChain([provider], order=["argos"])
    unit = TranslationUnit(id="u1", source="Hello", target="Viejo", status=UnitStatus.MT)

    chain.translate([unit], "en", "es")
    assert provider.calls == []
    assert unit.target == "Viejo"

    chain.translate([unit], "en", "es", force=True)
    assert len(provider.calls) == 1
    assert unit.target == "Nuevo"


def test_error_units_are_retried_without_force() -> None:
    provider = ScriptedProvider(
        "argos",
        behavior=lambda unit: ProviderResult(unit.id, "Corregido", 0.9),
    )
    chain = ProviderChain([provider], order=["argos"])
    unit = TranslationUnit(
        id="u1",
        source="Hello",
        target="Hello",
        status=UnitStatus.ERROR,
        notes="placeholders alterados por argos",
    )

    chain.translate([unit], "en", "es")

    assert len(provider.calls) == 1
    assert unit.status is UnitStatus.MT
    assert unit.target == "Corregido"
    assert unit.notes is None


def test_max_workers_one_and_four_are_deterministic() -> None:
    main_thread = threading.get_ident()

    def run(max_workers: int) -> tuple[list[tuple[str, UnitStatus]], list[int], int]:
        provider = ScriptedProvider(
            "argos",
            requires_network=True,
            behavior=lambda unit: ProviderResult(unit.id, f"T:{unit.source}", 0.9),
        )
        chain = ProviderChain(
            [provider],
            order=["argos"],
            max_workers=max_workers,
            batch_size=100,
        )
        units = [_unit(f"u{index}", f"text {index}") for index in range(40)]
        checkpoint_threads: list[int] = []

        chain.translate(
            units,
            "en",
            "es",
            checkpoint=lambda _units, _number: checkpoint_threads.append(
                threading.get_ident()
            ),
        )

        assert all(thread == main_thread for thread in checkpoint_threads)
        state = [(unit.target or "", unit.status) for unit in units]
        return state, provider.threads, len(provider.calls)

    serial_state, serial_threads, serial_calls = run(1)
    parallel_state, parallel_threads, parallel_calls = run(4)

    assert serial_state == parallel_state
    assert serial_calls == 1
    assert parallel_calls == 4
    assert all(thread != main_thread for thread in serial_threads + parallel_threads)


def test_low_fuzzy_threshold_argument_is_validated() -> None:
    with pytest.raises(ValueError, match="fuzzy_threshold"):
        ProviderChain([], fuzzy_threshold=1.5)


def test_batch_size_argument_is_validated() -> None:
    with pytest.raises(ValueError, match="batch_size"):
        ProviderChain([], batch_size=0)
