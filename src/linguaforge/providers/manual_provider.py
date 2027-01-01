"""Proveedor manual: revisión, exportación e importación de textos."""

from __future__ import annotations

import csv
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.core.translation_memory import TMEntry, TranslationMemory
from linguaforge.providers.base import TranslationProvider

CSV_HEADER = ("id", "status", "speaker", "source", "target", "notes")


@dataclass(slots=True)
class ImportReport:
    """Resumen de una importación de revisión."""

    updated: list[str] = field(default_factory=list)
    unchanged: int = 0
    unknown_ids: list[str] = field(default_factory=list)


class ManualProvider(TranslationProvider):
    """No traduce: prepara y aplica la revisión humana."""

    id = "manual"
    requires_network = False
    requires_gpu = False

    def is_available(self) -> tuple[bool, str]:
        """La revisión manual siempre está disponible."""
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        """No restringe pares de idiomas."""
        return True

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """No produce traducciones: las unidades pendientes siguen igual."""
        return []

    @staticmethod
    def needs_review(units: Sequence[TranslationUnit]) -> list[TranslationUnit]:
        """Devuelve las unidades en MT o TM_FUZZY."""
        return [
            unit
            for unit in units
            if unit.status in {UnitStatus.MT, UnitStatus.TM_FUZZY}
        ]

    @staticmethod
    def export_rows(units: Sequence[TranslationUnit]) -> list[dict[str, str]]:
        """Convierte las unidades en filas para CSV."""
        rows: list[dict[str, str]] = []
        for unit in units:
            rows.append(
                {
                    "id": unit.id,
                    "status": unit.status.value,
                    "speaker": unit.speaker or "",
                    "source": unit.source,
                    "target": unit.target or "",
                    "notes": unit.notes or "",
                }
            )
        return rows

    @staticmethod
    def write_csv(units: Sequence[TranslationUnit], path: Path | str) -> None:
        """Escribe la revisión en CSV UTF-8 con saltos `\\n`."""
        destination = Path(path)
        with destination.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=list(CSV_HEADER),
                lineterminator="\n",
            )
            writer.writeheader()
            writer.writerows(ManualProvider.export_rows(units))

    def apply_import(
        self,
        units: Sequence[TranslationUnit],
        rows: Sequence[Mapping[str, Any]],
        tm: TranslationMemory | None = None,
        src_lang: str = "en",
        tgt_lang: str = "es",
        mark_unchanged: bool = False,
    ) -> ImportReport:
        """Aplica filas de revisión; solo modifica ids existentes.

        Si se pasa `tm`, las unidades modificadas se guardan con
        `quality="human"`. Debe llamarse solo desde el hilo principal.
        """
        by_id = {unit.id: unit for unit in units}
        report = ImportReport()

        for row in rows:
            row_id = str(row.get("id") or "")
            unit = by_id.get(row_id)
            if unit is None:
                report.unknown_ids.append(row_id)
                continue

            new_target = row.get("target")
            if new_target is None:
                new_target = ""
            current_target = unit.target if unit.target is not None else ""
            if new_target == current_target:
                if (
                    mark_unchanged
                    and current_target != ""
                    and unit.status is not UnitStatus.REVIEWED
                ):
                    unit.status = UnitStatus.REVIEWED
                    report.updated.append(row_id)
                    if tm is not None:
                        tm.add(
                            TMEntry(
                                source=unit.mt_source or unit.source,
                                target=unit.target,
                                src_lang=src_lang,
                                tgt_lang=tgt_lang,
                                quality="human",
                            )
                        )
                else:
                    report.unchanged += 1
                continue

            unit.target = str(new_target)
            unit.status = UnitStatus.REVIEWED
            report.updated.append(row_id)
            if tm is not None:
                tm.add(
                    TMEntry(
                        source=unit.mt_source or unit.source,
                        target=unit.target,
                        src_lang=src_lang,
                        tgt_lang=tgt_lang,
                        quality="human",
                    )
                )

        return report
