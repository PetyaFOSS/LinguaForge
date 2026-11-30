"""Proveedor de memoria de traducción."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.core.translation_memory import TMEntry, TranslationMemory
from linguaforge.providers.base import TranslationProvider

MACHINE_EXACT_CONFIDENCE = 0.9


class TMProvider(TranslationProvider):
    """Consulta exacta y difusa sobre `TranslationMemory`."""

    id = "tm"
    requires_network = False
    requires_gpu = False

    def __init__(
        self,
        config: Mapping[str, Any],
        glossary: Glossary | None = None,
        tm: TranslationMemory | None = None,
        fuzzy_threshold: float | None = None,
    ) -> None:
        super().__init__(config, glossary)
        self.tm = tm
        if fuzzy_threshold is None:
            fuzzy_threshold = config.get("fuzzy_threshold", 0.85)
        self.fuzzy_threshold = float(fuzzy_threshold)

    def is_available(self) -> tuple[bool, str]:
        """Necesita una memoria de traducción configurada."""
        if self.tm is None:
            return False, "memoria de traducción no configurada"
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        """La memoria puede contener cualquier par de idiomas."""
        return True

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """Devuelve coincidencia exacta o sugerencia difusa."""
        if self.tm is None:
            return []

        results: list[ProviderResult] = []
        for unit in units:
            if not unit.source.strip():
                continue

            exact = self.tm.lookup_exact(unit.source, src_lang, tgt_lang)
            if exact is not None:
                human = exact.quality == "human"
                results.append(
                    ProviderResult(
                        unit_id=unit.id,
                        text=exact.target,
                        confidence=1.0 if human else MACHINE_EXACT_CONFIDENCE,
                        final=True,
                        status=UnitStatus.TM_EXACT if human else UnitStatus.MT,
                    )
                )
                continue

            fuzzy = self.tm.lookup_fuzzy(
                unit.source,
                self.fuzzy_threshold,
                src_lang,
                tgt_lang,
            )
            if fuzzy:
                entry, similarity = fuzzy[0]
                results.append(
                    ProviderResult(
                        unit_id=unit.id,
                        text=entry.target,
                        confidence=similarity,
                        final=False,
                        status=UnitStatus.TM_FUZZY,
                    )
                )
        return results

    def record(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
        project: str | None = None,
    ) -> int:
        """Guarda unidades revisadas o de MT en la TM.

        Debe llamarse solo desde el hilo principal: la conexión SQLite no
        admite escrituras desde hilos de trabajo.
        """
        if self.tm is None:
            return 0

        entries: list[TMEntry] = []
        for unit in units:
            if unit.target is None:
                continue
            if unit.status is UnitStatus.REVIEWED:
                quality = "human"
            elif unit.status is UnitStatus.MT:
                quality = "machine"
            else:
                continue

            if quality == "machine":
                existing = self.tm.lookup_exact(unit.source, src_lang, tgt_lang)
                if existing is not None and existing.quality == "human":
                    continue

            entries.append(
                TMEntry(
                    source=unit.source,
                    target=unit.target,
                    src_lang=src_lang,
                    tgt_lang=tgt_lang,
                    quality=quality,
                    project=project,
                )
            )
        return self.tm.add_many(entries)
