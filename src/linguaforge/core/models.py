"""Tipos de datos compartidos entre todas las capas de LinguaForge."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class UnitStatus(str, Enum):
    """Estado de una unidad de traducción."""

    PENDING = "pending"
    GLOSSARY = "glossary"  # coincidencia exacta de glosario
    TM_EXACT = "tm_exact"
    TM_FUZZY = "tm_fuzzy"  # sugerencia, requiere revisión
    MT = "mt"  # traducción automática, requiere revisión
    REVIEWED = "reviewed"  # editada/aprobada por humano
    ERROR = "error"


@dataclass(slots=True)
class TranslationUnit:
    """Una cadena traducible con su estado y su traducción."""

    id: str  # estable entre ejecuciones
    source: str  # texto original, SIN procesar (clave de inyección)
    mt_source: str | None = None  # texto para MT si difiere de `source`
    target: str | None = None
    status: UnitStatus = UnitStatus.PENDING
    provider: str | None = None
    kind: str = "dialogue"  # "dialogue" | "string"
    speaker: str | None = None
    context_prev: str | None = None  # líneas anteriores, útiles para LLM
    context_next: str | None = None  # línea siguiente, útil para LLM
    origin: str | None = None  # "game/script.rpy:12"
    notes: str | None = None
    confidence: float = 0.0  # 0.0–1.0


@dataclass(slots=True)
class ProviderResult:
    """Resultado de un proveedor para una sola unidad."""

    unit_id: str
    text: str | None
    confidence: float
    final: bool = False  # True = la cadena se detiene para esta unidad
    status: UnitStatus = UnitStatus.MT
    error: str | None = None


@dataclass(slots=True)
class DetectionResult:
    """Resultado de la detección de motor sobre una ruta."""

    engine_id: str | None  # None si ningún motor reconoce la ruta
    confidence: float  # 0.0–1.0
    details: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ExtractionResult:
    """Unidades extraídas junto con avisos no fatales."""

    units: list[TranslationUnit]
    warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class InjectionReport:
    """Resumen de una inyección de traducciones."""

    written_files: list[Path]
    backup_path: Path | None = None  # carpeta de respaldo creada, si hubo
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
