"""Cadena con proveedores offline reales y falsos, concurrencia y Argos."""

from __future__ import annotations

import json
import threading
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

import pytest

from linguaforge.core import placeholders as ph
from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.core.provider_chain import ProviderChain
from linguaforge.core.translation_memory import TMEntry, TranslationMemory
from linguaforge.providers import argos_provider
from linguaforge.providers.argos_provider import ArgosProvider
from linguaforge.providers.base import TranslationProvider
from linguaforge.providers.glossary_provider import GlossaryProvider
from linguaforge.providers.tm_provider import TMProvider

CORPUS_FIXTURE = (
    Path(__file__).resolve().parent / "fixtures" / "token_corpus_en.json"
)


class FixedProvider(TranslationProvider):
    """Proveedor falso determinista para probar fallback."""

    id = "fixed"

    def __init__(
        self,
        provider_id: str,
        *,
        available: bool = True,
        reason: str = "",
        behavior=None,
        requires_network: bool = False,
    ) -> None:
        super().__init__({})
        self.id = provider_id
        self.requires_network = requires_network
        self._available = available
        self._reason = reason
        self.behavior = behavior

    def is_available(self) -> tuple[bool, str]:
        return self._available, self._reason

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        return True

    def translate_batch(self, units, src_lang: str, tgt_lang: str):
        if self.behavior is None:
            return []
        return self.behavior(units)


def _unit(unit_id: str, source: str) -> TranslationUnit:
    return TranslationUnit(id=unit_id, source=source)


def test_chain_fallback_after_exception_and_unavailable(tmp_path: Path) -> None:
    memory = TranslationMemory(tmp_path / "tm.sqlite")
    glossary_provider = GlossaryProvider({}, Glossary([]))
    tm_provider = TMProvider({}, tm=memory)

    def explode(units: Sequence[TranslationUnit]) -> list[ProviderResult]:
        raise RuntimeError("proveedor roto")

    broken = FixedProvider("broken", behavior=explode)
    unavailable = FixedProvider(
        "unavailable",
        available=False,
        reason="no instalado",
    )
    working = FixedProvider(
        "working",
        behavior=lambda units: [
            ProviderResult(unit.id, "Hola", 0.8, final=True, status=UnitStatus.MT)
            for unit in units
        ],
    )

    chain = ProviderChain(
        [glossary_provider, tm_provider, broken, unavailable, working],
        order=["glossary", "tm", "broken", "unavailable", "working"],
    )
    unit = _unit("u1", "Hello")

    chain.translate([unit], "en", "es")

    assert unit.target == "Hola"
    assert unit.status is UnitStatus.MT
    assert unit.provider == "working"
    assert any("broken: error: proveedor roto" in w for w in chain.warnings)
    assert any("unavailable: no disponible: no instalado" in w for w in chain.warnings)
    memory.close()


class NetworkWriterProvider(TranslationProvider):
    """Proveedor de red falso que intenta escribir en la TM desde su hilo."""

    id = "fake_net"
    requires_network = True

    def __init__(self, tm: TranslationMemory) -> None:
        super().__init__({})
        self.tm = tm
        self.write_errors: list[str] = []

    def is_available(self) -> tuple[bool, str]:
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        return True

    def translate_batch(self, units, src_lang: str, tgt_lang: str):
        try:
            self.tm.add(
                TMEntry(
                    source=units[0].source,
                    target="escritura desde hilo",
                    src_lang=src_lang,
                    tgt_lang=tgt_lang,
                )
            )
        except Exception as exc:
            self.write_errors.append(type(exc).__name__)

        return [
            ProviderResult(
                unit.id,
                f"T:{unit.source}",
                0.9,
                final=True,
                status=UnitStatus.MT,
            )
            for unit in units
        ]


def _run_network_chain(
    tmp_path: Path,
    max_workers: int,
) -> tuple[list[tuple[str, UnitStatus, str | None]], list[str], list[int], int]:
    memory = TranslationMemory(tmp_path / f"tm-{max_workers}.sqlite")
    provider = NetworkWriterProvider(memory)
    units = [_unit(f"u{index}", f"text {index}") for index in range(20)]
    main_thread = threading.get_ident()
    checkpoint_threads: list[int] = []

    chain = ProviderChain(
        [provider],
        order=["fake_net"],
        max_workers=max_workers,
        batch_size=5,
    )
    chain.translate(
        units,
        "en",
        "es",
        checkpoint=lambda _units, _number: checkpoint_threads.append(
            threading.get_ident()
        ),
    )
    memory.close()

    state = [
        (unit.target or "", unit.status, unit.provider) for unit in units
    ]
    assert all(thread == main_thread for thread in checkpoint_threads)
    return state, provider.write_errors, checkpoint_threads, len(units)


def test_parallel_network_results_match_serial_and_writes_stay_main(
    tmp_path: Path,
) -> None:
    serial_state, serial_errors, serial_checkpoints, _ = _run_network_chain(
        tmp_path,
        1,
    )
    parallel_state, parallel_errors, parallel_checkpoints, total = _run_network_chain(
        tmp_path,
        4,
    )

    assert serial_state == parallel_state
    assert total == 20
    assert len(serial_checkpoints) == 4
    assert len(parallel_checkpoints) == 4

    for errors in (serial_errors, parallel_errors):
        assert errors
        assert all(error == "ProgrammingError" for error in errors)


@pytest.mark.argos
def test_argos_through_chain_keeps_placeholders() -> None:
    argos_provider._MODEL_CACHE.clear()
    provider = ArgosProvider({"src_lang": "en", "tgt_lang": "es"})
    chain = ProviderChain([provider], order=["argos"])
    unit = _unit("u1", "Hello, {b}[player]{/b}!")

    chain.translate([unit], "en", "es")

    print(f"target={unit.target!r} status={unit.status} warnings={chain.warnings}")
    assert unit.status is not UnitStatus.ERROR
    assert unit.target is not None
    for token in ("{b}", "[player]", "{/b}"):
        assert unit.target.count(token) == 1


MINI_CORPUS = [
    "Hello, {b}friend{/b}!",
    "Press {b}Start{/b} to continue.",
    "You have [gold] coins.",
    "Wait {w=0.5} for [player].",
    "Use %s to open the door.",
    "Literal {{braces}} and [[brackets]].",
    "Hello, {b}[player]{/b}!",
    "The {b}king{/b} has %s soldiers.",
    "Talk to [npc.name] now.",
    "Score: %d points.",
    "Are you sure? {b}Yes{/b} / {b}No{/b}",
    "Give [player] the %s.",
    "This is [a.b] and {i}important{/i}.",
    "Open the [[menu]] with %s.",
    "Wait, {w=0.5} {b}please{/b}.",
    "Use {{name}} to greet [player].",
    "The %s is {b}ready{/b}.",
    "{b}Warning:{/b} %s detected!",
    "Hello [player], you are %s.",
    "Press {b}OK{/b} to confirm, [player].",
]


@pytest.mark.argos
def test_argos_mini_corpus_placeholder_error_rate() -> None:
    argos_provider._MODEL_CACHE.clear()
    provider = ArgosProvider({"src_lang": "en", "tgt_lang": "es"})
    units = [
        _unit(f"u{index}", text)
        for index, text in enumerate(MINI_CORPUS)
    ]
    chain = ProviderChain([provider], order=["argos"], batch_size=10)

    chain.translate(units, "en", "es")

    errors = [unit.id for unit in units if unit.status is UnitStatus.ERROR]
    pending = [unit.id for unit in units if unit.status is UnitStatus.PENDING]
    print(
        "argos placeholders: "
        f"{len(errors)}/{len(units)} en ERROR; "
        f"{len(pending)}/{len(units)} en PENDING; "
        f"errores={errors}"
    )
    assert len(units) == len(MINI_CORPUS)


def test_token_corpus_fixture_shape() -> None:
    corpus = json.loads(CORPUS_FIXTURE.read_text(encoding="utf-8"))
    assert len(corpus) == 60
    assert Counter(item["group"] for item in corpus) == {
        "adjacent": 20,
        "separated": 15,
        "escapes": 10,
        "printf": 8,
        "control": 7,
    }
    assert all({"id", "source", "group"} <= set(item) for item in corpus)


@pytest.mark.argos
def test_argos_full_token_corpus_has_no_errors() -> None:
    argos_provider._MODEL_CACHE.clear()
    corpus = json.loads(CORPUS_FIXTURE.read_text(encoding="utf-8"))
    units = [
        _unit(item["id"], item["source"])
        for item in corpus
    ]
    provider = ArgosProvider({"src_lang": "en", "tgt_lang": "es"})
    chain = ProviderChain([provider], order=["argos"], batch_size=60)

    chain.translate(units, "en", "es")

    errors = [unit.id for unit in units if unit.status is UnitStatus.ERROR]
    stray = []
    missing = []
    fallback = []
    for unit in units:
        target = unit.target or ""
        masked_source, source_tokens = ph.mask(unit.source)
        masked_target, _ = ph.mask(target)
        if ph.has_stray_chars(masked_source, masked_target):
            stray.append(unit.id)
        for token, expected in Counter(source_tokens).items():
            if target.count(token) != expected:
                missing.append(unit.id)
                break
        if unit.notes == "traducción por segmentos":
            fallback.append(unit.id)

    print(
        "argos corpus 60: "
        f"ERROR={len(errors)} {errors}; "
        f"stray={len(stray)} {stray}; "
        f"placeholders_faltantes={len(missing)} {missing}; "
        f"respaldo={len(fallback)} {fallback}"
    )
    assert errors == []
    assert stray == []
    assert missing == []
    assert len(units) == 60
    assert provider.is_available() == (True, "")
