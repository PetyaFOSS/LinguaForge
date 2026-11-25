"""Stub genérico de proveedor cloud; no integra ningún servicio concreto.

Contrato propio de LinguaForge (no de un proveedor externo):

- ``POST <endpoint>`` con JSON ``{"text": ..., "source": ..., "target": ...}``.
- Cabecera ``Authorization: Bearer <clave>`` si ``api_key_env`` está definida.
- Respuesta JSON ``{"translation": "texto traducido"}``.

Cada servicio real necesita su propio adaptador; este módulo solo sirve de
plantilla y para probar el cableado de la cadena.
"""

from __future__ import annotations

import json
import logging
import os
import urllib.parse
import urllib.request
from collections.abc import Mapping, Sequence
from typing import Any

from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.providers.base import TranslationProvider

logger = logging.getLogger(__name__)


class CloudApiProvider(TranslationProvider):
    """Stub documentado para un servicio cloud con contrato JSON propio."""

    id: str = "cloud"
    requires_network: bool = True
    requires_gpu: bool = False
    supports_glossary: bool = False

    def __init__(
        self,
        config: Mapping[str, Any],
        glossary: Glossary | None = None,
    ) -> None:
        super().__init__(config, glossary)
        endpoint = str(config.get("endpoint", "")).strip()
        if endpoint:
            parsed = urllib.parse.urlparse(endpoint)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError(
                    "endpoint cloud debe usar http:// o https://"
                )
        self.endpoint = endpoint
        self.api_key_env = str(config.get("api_key_env", "")).strip()
        self.timeout = float(config.get("timeout", 30))

    def _api_key(self) -> str:
        if not self.api_key_env:
            return ""
        return os.environ.get(self.api_key_env, "")

    def is_available(self) -> tuple[bool, str]:
        """Valida endpoint y variable de entorno; no hace red."""
        if not self.endpoint:
            return False, "endpoint cloud no configurado"
        if not self.api_key_env:
            return (
                False,
                "api_key_env cloud no configurado; indica el nombre de la "
                "variable de entorno",
            )
        if not self._api_key():
            return (
                False,
                f"variable de entorno {self.api_key_env} no definida o vacía",
            )
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        return True

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """Una petición por unidad; los fallos no rompen el lote."""
        results: list[ProviderResult] = []
        logger.debug("cloud: %d unidades", len(units))

        for unit in units:
            if not unit.source.strip():
                continue
            if not self.endpoint:
                results.append(
                    ProviderResult(
                        unit.id,
                        None,
                        0.0,
                        error="endpoint cloud no configurado",
                    )
                )
                continue
            body = json.dumps(
                {
                    "text": unit.source,
                    "source": src_lang,
                    "target": tgt_lang,
                },
                ensure_ascii=False,
            ).encode("utf-8")
            headers = {
                "Content-Type": "application/json",
                "Accept": "application/json",
            }
            key = self._api_key()
            if key:
                headers["Authorization"] = f"Bearer {key}"
            try:
                request = urllib.request.Request(
                    self.endpoint,
                    data=body,
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(
                    request,
                    timeout=self.timeout,
                ) as response:
                    raw = response.read().decode("utf-8", errors="replace")
                payload = json.loads(raw)
                if not isinstance(payload, dict):
                    raise ValueError("respuesta JSON inválida")
                translation = payload.get("translation")
                if not isinstance(translation, str):
                    raise ValueError("respuesta sin translation")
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
                    translation,
                    0.5,
                    final=True,
                    status=UnitStatus.MT,
                )
            )
        return results
