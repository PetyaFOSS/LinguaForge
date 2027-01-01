"""Tipos de datos compartidos entre todas las capas de LinguaForge."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class UnitStatus(str, Enum):
    """Estado de una unidad de traducción."""

    PENDING = "pending"
    GLOSSARY = "glossary"
    TM_EXACT = "tm_exact"
    TM_FUZZY = "tm_fuzzy"
    MT = "mt"
    REVIEWED = "reviewed"
    ERROR = "error"


@dataclass(slots=True)
class TranslationUnit:
    """Una cadena traducible con su estado y su traducción."""

    id: str
    source: str
    target: str | None = None
    status: UnitStatus = UnitStatus.PENDING
    provider: str | None = None
    kind: str = "dialogue"
    speaker: str | None = None
    context_prev: str | None = None
    origin: str | None = None
    notes: str | None = None
    confidence: float = 0.0
    mt_source: str | None = None
    context_next: str | None = None


@dataclass(slots=True)
class ProviderResult:
    """Resultado de un proveedor para una sola unidad."""

    unit_id: str
    text: str | None
    confidence: float
    final: bool = False
    status: UnitStatus = UnitStatus.MT
    error: str | None = None


@dataclass(slots=True)
class DetectionResult:
    """Resultado de la detección de motor sobre una ruta."""

    engine_id: str | None
    confidence: float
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
    backup_path: Path | None = None
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
