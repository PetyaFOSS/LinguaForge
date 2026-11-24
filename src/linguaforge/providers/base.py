"""Interfaz base de los proveedores de traducción."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any, ClassVar

from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit


class TranslationProvider(ABC):
    """Proveedor de traducción enchufable."""

    id: ClassVar[str]
    requires_network: ClassVar[bool] = False
    requires_gpu: ClassVar[bool] = False
    supports_glossary: ClassVar[bool] = False

    def __init__(
        self,
        config: Mapping[str, Any],
        glossary: Glossary | None = None,
    ) -> None:
        self.config = dict(config)
        self.glossary = glossary

    @abstractmethod
    def is_available(self) -> tuple[bool, str]:
        """Devuelve `(ok, motivo si no está disponible)`."""

    @abstractmethod
    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        """Indica si el proveedor soporta el par de idiomas."""

    @abstractmethod
    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """Traduce un lote de unidades."""
