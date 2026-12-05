"""Proveedor de traducción local OPUS-MT con CTranslate2 (import perezoso)."""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from linguaforge.core.errors import ConfigError
from linguaforge.core.glossary import Glossary
from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.providers.base import TranslationProvider

logger = logging.getLogger(__name__)

_MODEL_NAMES = {
    "base": "opus-mt-en-es",
    "big": "opus-mt-tc-big-en-es",
    "ru": "opus-mt-ru-es",
}

_MODEL_PAIRS = {
    "base": ("en", "es"),
    "big": ("en", "es"),
    "ru": ("ru", "es"),
}

#: Posiciones máximas del modelo; por encima CTranslate2 falla y, si la unidad
#: comparte lote, arrastra a las demás.
_MAX_SOURCE_TOKENS = 512

_MODEL_CACHE: dict[tuple[str, str, int], _Bundle] = {}
_MODEL_LOCK = threading.Lock()


def _import_ctranslate2() -> Any:
    """Importa CTranslate2 solo cuando se necesita."""
    import ctranslate2

    return ctranslate2


def _import_sentencepiece() -> Any:
    """Importa SentencePiece solo cuando se necesita."""
    import sentencepiece

    return sentencepiece


def _default_model_root() -> Path:
    """Modelos: carpeta portable o la ruta histórica de Linux."""
    try:
        from linguaforge import platform as portability

        if portability.portable_root() is not None:
            return portability.models_dir() / "opus-mt"
    except Exception:
        pass
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "linguaforge" / "models" / "opus-mt"


@dataclass(slots=True)
class _Bundle:
    """Modelo y tokenizadores cargados una sola vez por proceso."""

    translator: Any
    source_sp: Any
    target_sp: Any
    target_token: str | None


class OpusMtProvider(TranslationProvider):
    """Traducción local en→es y ru→es con modelos OPUS-MT en CTranslate2."""

    id = "opus_mt"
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
        self.src_lang = src_lang or "en"
        self.tgt_lang = tgt_lang or "es"
        self.variant = self._resolve_variant(
            config.get("variant"), self.src_lang, self.tgt_lang
        )
        self.beam_size = self._validate_int(
            "beam_size", config.get("beam_size", 4), minimum=1
        )
        self.compute_type = self._validate_text(
            "compute_type", config.get("compute_type", "int8")
        )
        self.device = self._validate_text(
            "device", config.get("device", "cpu")
        )
        if self.device not in {"cpu", "cuda"}:
            raise ConfigError("providers.opus_mt.device debe ser 'cpu' o 'cuda'")
        self.max_batch_size = self._validate_int(
            "max_batch_size", config.get("max_batch_size", 32), minimum=1
        )
        self.intra_threads = self._validate_int(
            "intra_threads", config.get("intra_threads", 0), minimum=0
        )
        self.model_dir = self._resolve_model_dir(config.get("model_dir"))
        self._bundle: _Bundle | None = None

    # ------------------------------------------------------------ config

    @classmethod
    def _resolve_variant(
        cls, value: Any, src_lang: str, tgt_lang: str
    ) -> str:
        """Elige el modelo por par de idiomas si `variant` es auto/None."""
        if value is None or value == "auto":
            for variant, pair in _MODEL_PAIRS.items():
                if pair == (src_lang, tgt_lang):
                    return variant
            return "base"
        return cls._validate_variant(value)

    @staticmethod
    def _validate_variant(value: Any) -> str:
        if not isinstance(value, str) or value not in _MODEL_NAMES:
            raise ConfigError(
                "providers.opus_mt.variant debe ser 'auto', 'base', 'big' o 'ru'"
            )
        return value

    @staticmethod
    def _validate_int(key: str, value: Any, *, minimum: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError(
                f"providers.opus_mt.{key} debe ser un entero >= {minimum}"
            )
        if value < minimum:
            raise ConfigError(
                f"providers.opus_mt.{key} debe ser un entero >= {minimum}"
            )
        return value

    @staticmethod
    def _validate_text(key: str, value: Any) -> str:
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(
                f"providers.opus_mt.{key} debe ser un texto no vacío"
            )
        return value.strip()

    def _resolve_model_dir(self, value: Any) -> Path:
        if value is None:
            base = _default_model_root()
        elif isinstance(value, (str, os.PathLike)):
            base = Path(value).expanduser()
        else:
            raise ConfigError(
                "providers.opus_mt.model_dir debe ser una ruta de texto"
            )
        if (base / "model.bin").is_file():
            return base
        return base / _MODEL_NAMES[self.variant]

    # ------------------------------------------------------------ estado

    def is_available(self) -> tuple[bool, str]:
        """Comprueba extra, directorio y archivos del modelo, sin red."""
        try:
            _import_ctranslate2()
            _import_sentencepiece()
        except Exception:
            return (
                False,
                "faltan ctranslate2/sentencepiece; ejecuta: "
                'pip install "linguaforge[opus]"',
            )

        if not self.model_dir.is_dir():
            return (
                False,
                f"modelo OPUS-MT no instalado en {self.model_dir}; "
                f"ejecuta: scripts/install_models.sh --model {self.variant}",
            )

        required = ["model.bin", "source.spm", "target.spm"]
        missing = [
            name for name in required if not (self.model_dir / name).is_file()
        ]
        vocabulary = (
            (self.model_dir / "shared_vocabulary.json").is_file()
            or (self.model_dir / "shared_vocabulary.txt").is_file()
        )
        if not vocabulary:
            missing.append("shared_vocabulary.json/.txt")
        if missing:
            return (
                False,
                "modelo OPUS-MT incompleto en "
                f"{self.model_dir} (faltan: {', '.join(missing)}); "
                f"ejecuta: scripts/install_models.sh --model {self.variant}",
            )
        return True, ""

    def supports(self, src_lang: str, tgt_lang: str) -> bool:
        """El modelo elegido cubre exactamente el par solicitado."""
        return _MODEL_PAIRS.get(self.variant) == (src_lang, tgt_lang)

    # ---------------------------------------------------------- carga

    @staticmethod
    def _read_target_token(model_dir: Path) -> str | None:
        info = model_dir / "model_info.json"
        if not info.is_file():
            return None
        try:
            data = json.loads(info.read_text(encoding="utf-8"))
        except Exception:
            return None
        if not isinstance(data, dict):
            return None
        token = data.get("target_token")
        if isinstance(token, str) and token.strip():
            return token.strip()
        return None

    def _load(self) -> _Bundle:
        if self._bundle is not None:
            return self._bundle
        key = (
            str(self.model_dir),
            self.compute_type,
            self.intra_threads,
            self.device,
        )
        with _MODEL_LOCK:
            cached = _MODEL_CACHE.get(key)
            if cached is not None:
                self._bundle = cached
                return cached
            ct2 = _import_ctranslate2()
            spm = _import_sentencepiece()
            source_sp = spm.SentencePieceProcessor(
                model_file=str(self.model_dir / "source.spm")
            )
            target_sp = spm.SentencePieceProcessor(
                model_file=str(self.model_dir / "target.spm")
            )
            try:
                translator = ct2.Translator(
                    str(self.model_dir),
                    device=self.device,
                    compute_type=self.compute_type,
                    intra_threads=self.intra_threads,
                )
            except Exception:
                if self.device != "cuda":
                    raise
                # Si CUDA no está disponible para este modelo, se conserva la
                # extracción en CPU en vez de dejar las unidades sin traducir.
                translator = ct2.Translator(
                    str(self.model_dir),
                    device="cpu",
                    compute_type="int8",
                    intra_threads=0,
                )
            bundle = _Bundle(
                translator=translator,
                source_sp=source_sp,
                target_sp=target_sp,
                target_token=self._read_target_token(self.model_dir),
            )
            _MODEL_CACHE[key] = bundle
            self._bundle = bundle
            return bundle

    # ------------------------------------------------------ traducción

    def translate_batch(
        self,
        units: Sequence[TranslationUnit],
        src_lang: str,
        tgt_lang: str,
    ) -> list[ProviderResult]:
        """Traduce por lotes; un fallo se devuelve por unidad, sin excepción."""
        started = time.perf_counter()
        if not self.supports(src_lang, tgt_lang):
            pair = "→".join(_MODEL_PAIRS.get(self.variant, ("?", "?")))
            message = (
                f"OPUS-MT variante {self.variant} solo soporta {pair}, no "
                f"{src_lang}→{tgt_lang}"
            )
            return [
                ProviderResult(
                    unit_id=unit.id,
                    text=None,
                    confidence=0.0,
                    error=message,
                )
                for unit in units
            ]

        available, reason = self.is_available()
        if not available:
            return [
                ProviderResult(
                    unit_id=unit.id,
                    text=None,
                    confidence=0.0,
                    error=reason,
                )
                for unit in units
            ]

        try:
            bundle = self._load()
        except Exception as exc:
            message = f"no se pudo cargar el modelo OPUS-MT: {exc}"
            return [
                ProviderResult(
                    unit_id=unit.id,
                    text=None,
                    confidence=0.0,
                    error=message,
                )
                for unit in units
            ]

        pending = [unit for unit in units if unit.source.strip()]
        results: list[ProviderResult] = []
        prepared: list[tuple[TranslationUnit, list[str]]] = []
        for unit in pending:
            tokens = bundle.source_sp.encode(unit.source, out_type=str)
            if bundle.target_token:
                tokens = [bundle.target_token, *tokens]
            # El modelo convertido necesita el EOS explícito; sin él la
            # salida degenera. Verificado con opus-mt-en-es real.
            tokens = [*tokens, "</s>"]
            if len(tokens) > _MAX_SOURCE_TOKENS:
                unit.notes = (
                    "unidad demasiado larga "
                    f"({len(tokens)} tokens > {_MAX_SOURCE_TOKENS}); "
                    "pendiente de traducción"
                )
                results.append(
                    ProviderResult(
                        unit_id=unit.id,
                        text=None,
                        confidence=0.0,
                        error=unit.notes,
                    )
                )
                continue
            prepared.append((unit, tokens))

        for start in range(0, len(prepared), self.max_batch_size):
            chunk_rows = prepared[start : start + self.max_batch_size]
            chunk = [unit for unit, _tokens in chunk_rows]
            source_tokens = [tokens for _unit, tokens in chunk_rows]

            try:
                translated = bundle.translator.translate_batch(
                    source_tokens,
                    beam_size=self.beam_size,
                    max_batch_size=self.max_batch_size,
                )
            except Exception as exc:
                if self.device == "cuda":
                    # CUDA puede estar anunciado pero faltar libcublas/cuDNN.
                    # Se reintenta en CPU una vez para no dejar el lote vacío.
                    self.device = "cpu"
                    self.compute_type = "int8"
                    self._bundle = None
                    try:
                        bundle = self._load()
                        translated = bundle.translator.translate_batch(
                            source_tokens,
                            beam_size=self.beam_size,
                            max_batch_size=self.max_batch_size,
                        )
                    except Exception as retry_exc:
                        exc = retry_exc
                    else:
                        exc = None
                if exc is not None:
                    for unit in chunk:
                        results.append(
                            ProviderResult(
                                unit_id=unit.id,
                                text=None,
                                confidence=0.0,
                                error=str(exc),
                            )
                        )
                    continue

            for unit, result in zip(chunk, translated):
                try:
                    hypothesis = list(result.hypotheses[0])
                    if hypothesis and hypothesis[-1] == "</s>":
                        hypothesis = hypothesis[:-1]
                    text = bundle.target_sp.decode(hypothesis)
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
                if not text.strip():
                    results.append(
                        ProviderResult(
                            unit_id=unit.id,
                            text=None,
                            confidence=0.0,
                            error="traducción OPUS-MT vacía",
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
        if pending:
            logger.info(
                "opus_mt: %d unidades en %.2fs (%.1f u/s)",
                len(pending),
                elapsed,
                len(pending) / max(elapsed, 1e-9),
            )
        return results
