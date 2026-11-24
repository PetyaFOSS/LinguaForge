"""Proveedor de coincidencias exactas de glosario."""

from __future__ import annotations

from collections.abc import Sequence

from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.providers.base import TranslationProvider


class GlossaryProvider(TranslationProvider):
    """Aplica el glosario solo cuando la unidad completa coincide."""

    id = "glossary"
    requires_network = False
    requires_gpu = False
    supports_glossary = True

    def is_available(self) -> tuple[bool, str]:
        """Un glosario vacío sigue siendo un proveedor válido."""
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        """El glosario no restringe pares de idiomas."""
        return True

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """Devuelve resultados solo para las unidades con coincidencia exacta."""
        if self.glossary is None:
            return []

        results: list[ProviderResult] = []
        for unit in units:
            entry = self.glossary.lookup_exact(unit.source)
            if entry is None:
                continue
            text = unit.source if entry.type == "dnt" else entry.target
            results.append(
                ProviderResult(
                    unit_id=unit.id,
                    text=text,
                    confidence=1.0,
                    final=True,
                    status=UnitStatus.GLOSSARY,
                )
            )
        return results
