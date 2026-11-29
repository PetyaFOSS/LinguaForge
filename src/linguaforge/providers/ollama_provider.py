"""Proveedor de traducción contra Ollama mediante HTTP estándar."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping, Sequence
from typing import Any, ClassVar

from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.providers.base import TranslationProvider

logger = logging.getLogger(__name__)


class OllamaProvider(TranslationProvider):
    """Traducción con un modelo local servido por Ollama."""

    id: ClassVar[str] = "ollama"
    requires_network: ClassVar[bool] = True
    requires_gpu: ClassVar[bool] = False
    supports_glossary: ClassVar[bool] = False

    def __init__(
        self,
        config: Mapping[str, Any],
        glossary: Glossary | None = None,
    ) -> None:
        super().__init__(config, glossary)
        host = str(config.get("host", "http://127.0.0.1:11434")).rstrip("/")
        parsed = urllib.parse.urlparse(host)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(
                "host de Ollama debe usar http:// o https://"
            )
        self.host = host
        self.model = str(config.get("model", "")).strip()
        self.temperature = float(config.get("temperature", 0.2))
        self.timeout = float(config.get("timeout", 30))
        raw_num_ctx = config.get("num_ctx")
        self.num_ctx = int(raw_num_ctx) if raw_num_ctx is not None else None

    # ------------------------------------------------------------ estado

    def _request_json(
        self,
        method: str,
        path: str,
        payload: Mapping[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            f"{self.host}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        with urllib.request.urlopen(
            request,
            timeout=self.timeout if timeout is None else timeout,
        ) as response:
            body = response.read().decode("utf-8", errors="replace")
        parsed = json.loads(body)
        if not isinstance(parsed, dict):
            raise ValueError("respuesta JSON de Ollama no es un objeto")
        return parsed

    def is_available(self) -> tuple[bool, str]:
        """Comprueba servidor y modelo con un timeout corto."""
        if not self.model:
            return (
                False,
                "modelo de Ollama no configurado; ejecuta: "
                "ollama pull <modelo>",
            )
        try:
            tags = self._request_json("GET", "/api/tags", timeout=3)
        except Exception:
            return (
                False,
                f"servidor Ollama no responde en {self.host}; "
                "ejecuta: ollama serve",
            )

        models = tags.get("models", [])
        names: set[str] = set()
        if isinstance(models, list):
            for item in models:
                if isinstance(item, dict) and isinstance(item.get("name"), str):
                    names.add(item["name"])
        installed = self.model in names or any(
            name.split(":", 1)[0] == self.model for name in names
        )
        if not installed:
            return (
                False,
                f"modelo {self.model} no encontrado; ejecuta: "
                f"ollama pull {self.model}",
            )
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        """El modelo se encarga de cualquier par que conozca."""
        return True

    # ---------------------------------------------------------- traducción

    @staticmethod
    def _system_prompt(src_lang: str, tgt_lang: str) -> str:
        return (
            f"Translate the user's text from {src_lang} to {tgt_lang}. "
            "Return only the translated text, without quotes or explanations. "
            "Preserve exactly every token of the form XPH0X, XPH1X, etc."
        )

    @staticmethod
    def _user_prompt(unit: TranslationUnit) -> str:
        lines: list[str] = []
        if unit.context_prev:
            lines.append(
                "Previous lines (context only, do not translate):\n"
                f"{unit.context_prev}"
            )
        if unit.context_next:
            lines.append(
                "Next line (context only, do not translate):\n"
                f"{unit.context_next}"
            )
        if unit.speaker:
            lines.append(f"Speaker (context only): {unit.speaker}")
        if unit.origin:
            lines.append(f"Scene (context only): {unit.origin}")
        lines.append(f"Text to translate:\n{unit.source}")
        return "\n\n".join(lines)

    @staticmethod
    def _clean_response(text: str, source: str) -> str:
        cleaned = text.strip()
        source_quoted = (
            len(source) >= 2
            and source[0] == source[-1]
            and source[0] in {'"', "'"}
        )
        if (
            not source_quoted
            and len(cleaned) >= 2
            and cleaned[0] == cleaned[-1]
            and cleaned[0] in {'"', "'"}
        ):
            cleaned = cleaned[1:-1].strip()
        return cleaned

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """Hace una petición `/api/chat` por unidad."""
        results: list[ProviderResult] = []
        logger.debug("ollama: %d unidades", len(units))

        for unit in units:
            if not unit.source.strip():
                continue
            options: dict[str, Any] = {"temperature": self.temperature}
            if self.num_ctx is not None:
                options["num_ctx"] = self.num_ctx
            payload = {
                "model": self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": self._system_prompt(src_lang, tgt_lang),
                    },
                    {
                        "role": "user",
                        "content": self._user_prompt(unit),
                    },
                ],
                "stream": False,
                "options": options,
            }
            try:
                response = self._request_json("POST", "/api/chat", payload)
                message = response.get("message")
                if not isinstance(message, dict):
                    raise ValueError("respuesta sin message")
                content = message.get("content")
                if not isinstance(content, str):
                    raise ValueError("respuesta sin message.content")
                text = self._clean_response(content, unit.source)
                if not text:
                    raise ValueError("respuesta vacía")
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
                    confidence=0.6,
                    final=True,
                    status=UnitStatus.MT,
                )
            )
        return results
