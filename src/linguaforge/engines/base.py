"""Interfaz base de los plugins de motor."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, ClassVar

from linguaforge.core.models import (
    DetectionResult,
    ExtractionResult,
    InjectionReport,
    TranslationUnit,
)


class EnginePlugin(ABC):
    """Motor de juego enchufable (extracción e inyección)."""

    id: ClassVar[str]
    name: ClassVar[str]
    version: ClassVar[str]
    api_version: ClassVar[int] = 1

    @abstractmethod
    def detect(self, path: Path) -> DetectionResult:
        """Detecta si `path` pertenece a este motor."""

    @abstractmethod
    def extract(
        self,
        path: Path,
        workspace: Path,
        opts: Mapping[str, Any],
    ) -> ExtractionResult:
        """Extrae las unidades traducibles a un espacio de trabajo."""

    @abstractmethod
    def inject(
        self,
        path: Path,
        units: Sequence[TranslationUnit],
        workspace: Path,
        opts: Mapping[str, Any],
    ) -> InjectionReport:
        """Inyecta las traducciones en el juego."""

    def validate_environment(self) -> list[str]:
        """Devuelve problemas del entorno; vacío si todo está bien."""
        return []
