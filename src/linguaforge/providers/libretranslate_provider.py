"""Proveedor de traducción contra una instancia de LibreTranslate."""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping, Sequence
from typing import Any

from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.providers.base import TranslationProvider

logger = logging.getLogger(__name__)


class LibreTranslateProvider(TranslationProvider):
    """Traducción por HTTP con la API de LibreTranslate."""

    id = "libretranslate"
    requires_network = True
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
        host = str(config.get("host", "http://127.0.0.1:5000")).rstrip("/")
        parsed = urllib.parse.urlparse(host)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(
                "host de LibreTranslate debe usar http:// o https://"
            )
        self.host = host
        self.api_key_env = str(config.get("api_key_env", "")).strip()
        self.timeout = float(config.get("timeout", 30))
        self.src_lang = src_lang or str(config.get("src_lang") or "en")
        self.tgt_lang = tgt_lang or str(config.get("tgt_lang") or "es")

    def _api_key(self) -> str:
        if not self.api_key_env:
            return ""
        return os.environ.get(self.api_key_env, "")

    def _get_json(self, path: str, timeout: float) -> Any:
        request = urllib.request.Request(
            f"{self.host}{path}",
            headers={"Accept": "application/json"},
            method="GET",
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
        return json.loads(body)

    def is_available(self) -> tuple[bool, str]:
        """Comprueba el servidor y el par configurado en `/languages`."""
        try:
            languages = self._get_json("/languages", timeout=3)
        except Exception:
            return (
                False,
                f"servidor LibreTranslate no responde en {self.host}",
            )
        if not isinstance(languages, list):
            return False, "respuesta de /languages inválida"
        codes = {
            item.get("code")
            for item in languages
            if isinstance(item, dict) and isinstance(item.get("code"), str)
        }
        if self.src_lang not in codes or self.tgt_lang not in codes:
            return (
                False,
                f"par {self.src_lang}-{self.tgt_lang} no soportado por "
                "LibreTranslate",
            )
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        """La disponibilidad concreta la decide `is_available`."""
        return True

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """Hace una petición `POST /translate` por unidad."""
        results: list[ProviderResult] = []
        logger.debug("libretranslate: %d unidades", len(units))

        for unit in units:
            if not unit.source.strip():
                continue
            data = {
                "q": unit.source,
                "source": src_lang,
                "target": tgt_lang,
                "format": "text",
            }
            key = self._api_key()
            if key:
                data["api_key"] = key
            try:
                request = urllib.request.Request(
                    f"{self.host}/translate",
                    data=urllib.parse.urlencode(data).encode("utf-8"),
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Accept": "application/json",
                    },
                    method="POST",
                )
                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout,
                ) as response:
                    body = response.read().decode("utf-8", errors="replace")
                payload = json.loads(body)
                if not isinstance(payload, dict):
                    raise ValueError("respuesta JSON inválida")
                text = payload.get("translatedText")
                if not isinstance(text, str):
                    raise ValueError("respuesta sin translatedText")
            except Exception as exc:
                results.append(
                    ProviderResult(
                        unit.id,
                        None,
                        0.0,
                        error=str(exc),
                    )
                )
                continue
            results.append(
                ProviderResult(
                    unit.id,
                    text,
                    0.5,
                    final=True,
                    status=UnitStatus.MT,
                )
            )
        return results
