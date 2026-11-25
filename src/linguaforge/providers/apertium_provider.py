"""Proveedor de traducción con el binario local de Apertium."""

from __future__ import annotations

import logging
import re
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from typing import Any

from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.providers.base import TranslationProvider

logger = logging.getLogger(__name__)

#: Códigos ISO 639-1 → ISO 639-3 usados por los paquetes de Apertium.
ISO3 = {
    "ca": "cat",
    "de": "deu",
    "en": "eng",
    "es": "spa",
    "fr": "fra",
    "it": "ita",
    "nl": "nld",
    "pt": "por",
    "ro": "ron",
    "ru": "rus",
    "sv": "swe",
}
_MODE_RE = re.compile(r"^[a-z]{2,3}-[a-z]{2,3}$")


class ApertiumProvider(TranslationProvider):
    """Traducción local mediante una tubería Apertium instalada."""

    id = "apertium"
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
        self.timeout = float(config.get("timeout", 30))

    @staticmethod
    def _mode_for(src_lang: str, tgt_lang: str) -> str | None:
        source = ISO3.get(src_lang)
        target = ISO3.get(tgt_lang)
        if source is None or target is None:
            return None
        return f"{source}-{target}"

    @staticmethod
    def _executable() -> str | None:
        return shutil.which("apertium")

    def _modes(self) -> set[str]:
        executable = self._executable()
        if executable is None:
            return set()
        try:
            completed = subprocess.run(
                [executable, "-l"],
                shell=False,
                capture_output=True,
                text=True,
                timeout=5,
            )
        except (OSError, subprocess.TimeoutExpired):
            return set()
        if completed.returncode != 0:
            return set()
        modes: set[str] = set()
        for line in completed.stdout.splitlines():
            token = line.strip().split()[0] if line.strip() else ""
            if _MODE_RE.match(token):
                modes.add(token)
        return modes

    def is_available(self) -> tuple[bool, str]:
        """Comprueba el binario y el modo del par configurado."""
        if self._executable() is None:
            return (
                False,
                "apertium no está instalado; instala el paquete apertium",
            )
        mode = self._mode_for(self.src_lang, self.tgt_lang)
        if mode is None:
            return (
                False,
                f"par no soportado: {self.src_lang}-{self.tgt_lang}; "
                "añade el par a Apertium",
            )
        if mode not in self._modes():
            return (
                False,
                f"modo {mode} no instalado; instala el par "
                f"(por ejemplo, apertium-{mode})",
            )
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        mode = self._mode_for(src_lang, tgt_lang)
        return mode is not None and mode in self._modes()

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """Traduce cada unidad con una invocación del binario."""
        executable = self._executable()
        mode = self._mode_for(src_lang, tgt_lang)
        results: list[ProviderResult] = []
        logger.debug("apertium: %d unidades", len(units))

        for unit in units:
            if not unit.source.strip():
                continue
            if executable is None or mode is None:
                results.append(
                    ProviderResult(
                        unit.id,
                        None,
                        0.0,
                        error="apertium o el par no están disponibles",
                    )
                )
                continue
            try:
                completed = subprocess.run(
                    [executable, "-u", mode],
                    shell=False,
                    input=unit.source,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout,
                )
            except subprocess.TimeoutExpired:
                results.append(
                    ProviderResult(unit.id, None, 0.0, error="timeout")
                )
                continue
            except OSError as exc:
                results.append(
                    ProviderResult(unit.id, None, 0.0, error=str(exc))
                )
                continue

            if completed.returncode != 0:
                detail = (completed.stderr or "").strip()[:500]
                results.append(
                    ProviderResult(
                        unit.id,
                        None,
                        0.0,
                        error=f"apertium salió con código "
                        f"{completed.returncode}: {detail}",
                    )
                )
                continue

            text = completed.stdout.strip()
            if text.count("*") > unit.source.count("*"):
                results.append(
                    ProviderResult(
                        unit.id,
                        None,
                        0.0,
                        error="Apertium añadió el marcador * de desconocida",
                    )
                )
                continue
            results.append(
                ProviderResult(
                    unit.id,
                    text,
                    0.45,
                    final=True,
                    status=UnitStatus.MT,
                )
            )
        return results
