"""Proveedor de traducción automática con Argos Translate (import perezoso)."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from typing import Any

from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.providers.base import TranslationProvider

logger = logging.getLogger(__name__)

# Caché de modelos por proceso: (src_lang, tgt_lang) -> objeto de traducción.
_MODEL_CACHE: dict[tuple[str, str], Any] = {}
_MODEL_LOCK = threading.Lock()


def _import_package() -> Any:
    """Importa `argostranslate.package` solo cuando se necesita."""
    from argostranslate import package

    return package


def _import_translate() -> Any:
    """Importa `argostranslate.translate` solo cuando se necesita."""
    from argostranslate import translate

    return translate


def _pair_installed(src_lang: str, tgt_lang: str) -> bool:
    """Comprueba si el par está instalado, sin cargar modelos."""
    package = _import_package()
    return any(
        entry.from_code == src_lang and entry.to_code == tgt_lang
        for entry in package.get_installed_packages()
    )


@contextmanager
def _offline_stanza() -> Iterator[None]:
    """Evita que Stanza refresque su índice de recursos mientras se traduce.

    `stanza.Pipeline` documenta `download_method`; se usa `NONE` para que
    cargue exclusivamente los recursos locales. El parche es temporal y se
    restaura al salir.
    """
    try:
        import stanza
        from stanza.pipeline.core import DownloadMethod
    except Exception:
        yield
        return

    original_pipeline = stanza.Pipeline

    def offline_pipeline(*args: Any, **kwargs: Any) -> Any:
        kwargs.setdefault("download_method", DownloadMethod.NONE)
        return original_pipeline(*args, **kwargs)

    stanza.Pipeline = offline_pipeline  # type: ignore[assignment]
    try:
        yield
    finally:
        stanza.Pipeline = original_pipeline  # type: ignore[assignment]


class ArgosProvider(TranslationProvider):
    """Traducción local con Argos Translate en CPU."""

    id = "argos"
    requires_network = False
    requires_gpu = False
    supports_glossary = False

    def __init__(
        self,
        config: Mapping[str, Any],
        glossary: Glossary | None = None,
        src_lang: str | None = None,
        tgt_lang: str | None = None,
    ) -> None:
        super().__init__(config, glossary)
        self.src_lang = src_lang or str(config.get("src_lang") or "en")
        self.tgt_lang = tgt_lang or str(config.get("tgt_lang") or "es")

    def is_available(self) -> tuple[bool, str]:
        """Comprueba Argos y el paquete del par configurado."""
        try:
            package = _import_package()
        except Exception:
            return (
                False,
                "argostranslate no instalado; ejecuta: "
                "pip install 'linguaforge[argos]'",
            )

        try:
            installed = package.get_installed_packages()
        except Exception as exc:
            return False, f"argostranslate no disponible: {exc}"

        found = any(
            entry.from_code == self.src_lang and entry.to_code == self.tgt_lang
            for entry in installed
        )
        if not found:
            return (
                False,
                f"paquete {self.src_lang}→{self.tgt_lang} no instalado; "
                "ejecuta: linguaforge models install argos "
                f"--src {self.src_lang} --tgt {self.tgt_lang}",
            )
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        """True solo si ese par concreto está instalado."""
        try:
            return _pair_installed(src_lang, tgt_lang)
        except Exception:
            return False

    @staticmethod
    def _translation(src_lang: str, tgt_lang: str) -> Any:
        """Carga el modelo una sola vez por par y proceso."""
        key = (src_lang, tgt_lang)
        with _MODEL_LOCK:
            cached = _MODEL_CACHE.get(key)
            if cached is not None:
                return cached
            translate = _import_translate()
            translation = translate.get_translation_from_codes(src_lang, tgt_lang)
            _MODEL_CACHE[key] = translation
            return translation

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """Traduce unidad por unidad; un fallo no detiene el lote."""
        started = time.perf_counter()
        results: list[ProviderResult] = []

        with _offline_stanza():
            for unit in units:
                if not unit.source.strip():
                    continue
                try:
                    translation = self._translation(src_lang, tgt_lang)
                    text = translation.translate(unit.source)
                except Exception as exc:
                    results.append(
                        ProviderResult(
                            unit_id=unit.id,
                            text=None,
                            confidence=0.0,
                            error=str(exc),
                        )
                    )
                    continue

                results.append(
                    ProviderResult(
                        unit_id=unit.id,
                        text=text,
                        confidence=0.5,
                        final=True,
                        status=UnitStatus.MT,
                    )
                )

        elapsed = time.perf_counter() - started
        total = len(units)
        if total:
            logger.info(
                "argos: %d unidades en %.2fs (%.1f u/s)",
                total,
                elapsed,
                total / max(elapsed, 1e-9),
            )
        return results
