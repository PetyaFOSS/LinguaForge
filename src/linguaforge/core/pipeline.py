"""Orquestación del pipeline: extract, translate, revisión e inject."""

from __future__ import annotations

import inspect
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from linguaforge.core.config import Config
from linguaforge.core.errors import EngineNotFoundError, ProviderUnavailableError
from linguaforge.core.performance import resolve_profile
from linguaforge.core.models import (
    DetectionResult,
    ExtractionResult,
    InjectionReport,
    TranslationUnit,
)
from linguaforge.core.plugin_loader import (
    discover_engine_plugins,
    discover_provider_classes,
    select_engine,
)
from linguaforge.core.project import Project
from linguaforge.core.provider_chain import ProviderChain
from linguaforge.engines.base import EnginePlugin
from linguaforge.providers.apertium_provider import ApertiumProvider
from linguaforge.providers.argos_provider import ArgosProvider
from linguaforge.providers.base import TranslationProvider
from linguaforge.providers.cloud_api_provider import CloudApiProvider
from linguaforge.providers.glossary_provider import GlossaryProvider
from linguaforge.providers.libretranslate_provider import LibreTranslateProvider
from linguaforge.providers.manual_provider import ImportReport, ManualProvider
from linguaforge.providers.ollama_provider import OllamaProvider
from linguaforge.providers.opus_mt_provider import OpusMtProvider
from linguaforge.providers.tm_provider import TMProvider


@dataclass(slots=True)
class TranslateReport:
    """Resultado de una pasada de traducción."""

    units: list[TranslationUnit]
    warnings: list[str] = field(default_factory=list)


def _engine_for(
    project: Project,
    engine_id: str | None = None,
) -> tuple[EnginePlugin, DetectionResult | None]:
    engines = discover_engine_plugins()
    selected_id = engine_id or project.config.project.engine
    if selected_id and selected_id != "auto":
        for engine in engines:
            if engine.id == selected_id:
                return engine, None
        raise EngineNotFoundError(f"motor no reconocido: {selected_id}")
    engine, detected = select_engine(project.game_path, engines)
    return engine, detected


def _engine_opts(
    project: Project,
    engine: EnginePlugin,
    extra: Mapping[str, Any],
) -> dict[str, Any]:
    options = dict(project.config.engine_options.get(engine.id, {}))
    options.update({key: value for key, value in extra.items() if value is not None})
    return options


def extract(
    project: Project,
    *,
    sdk: Path | str | None = None,
    timeout: float | None = None,
    copy_mode: str | None = None,
    link_threshold: int | None = None,
    include_common: bool | None = None,
    source_lang: str | None = None,
) -> ExtractionResult:
    """Extrae unidades con el plugin de motor y guarda units.json."""
    engine, _ = _engine_for(project)
    options = _engine_opts(
        project,
        engine,
        {
            "sdk": sdk,
            "timeout": timeout,
            "copy_mode": copy_mode,
            "link_threshold": link_threshold,
            "include_common": include_common,
            "source_lang": (
                source_lang
                if source_lang is not None
                else project.config.project.source_lang
            ),
        },
    )
    result = engine.extract(project.game_path, project.workspace, options)
    project.save_units(result.units, engine=engine.id)
    return result


def _provider_classes() -> dict[str, type[TranslationProvider]]:
    classes: dict[str, type[TranslationProvider]] = {
        "glossary": GlossaryProvider,
        "tm": TMProvider,
        "argos": ArgosProvider,
        "opus_mt": OpusMtProvider,
        "apertium": ApertiumProvider,
        "libretranslate": LibreTranslateProvider,
        "ollama": OllamaProvider,
        "cloud": CloudApiProvider,
        "manual": ManualProvider,
    }
    for provider_class in discover_provider_classes():
        classes[provider_class.id] = provider_class
    return classes


def _instantiate_provider(
    provider_class: type[TranslationProvider],
    config: Mapping[str, Any],
    glossary,
    project: Project,
    src_lang: str,
    tgt_lang: str,
) -> TranslationProvider:
    kwargs: dict[str, Any] = {}
    parameters = inspect.signature(provider_class.__init__).parameters
    if "tm" in parameters:
        kwargs["tm"] = project.tm
    if "src_lang" in parameters:
        kwargs["src_lang"] = src_lang
    if "tgt_lang" in parameters:
        kwargs["tgt_lang"] = tgt_lang
    return provider_class(config, glossary, **kwargs)


def build_providers(
    project: Project,
    order: Sequence[str],
    *,
    offline: bool = False,
    opus_variant: str | None = None,
    performance: str | None = None,
) -> tuple[list[TranslationProvider], TMProvider]:
    """Construye la cadena y el registrador de TM."""
    config: Config = project.config
    glossary = project.load_glossary()
    classes = _provider_classes()
    providers: list[TranslationProvider] = []

    for provider_id in order:
        provider_class = classes.get(provider_id)
        if provider_class is None:
            raise ProviderUnavailableError(
                f"proveedor no configurado: {provider_id}"
            )
        section = config.providers.get(provider_id)
        if section is not None and not section.enabled:
            continue
        options = dict(section.options) if section is not None else {}
        options = {
            "fuzzy_threshold": config.chain.fuzzy_threshold,
            **options,
        }
        if provider_id == "opus_mt":
            if opus_variant:
                options["variant"] = opus_variant
            options.update(resolve_profile(performance))
        provider = _instantiate_provider(
            provider_class,
            options,
            glossary,
            project,
            config.project.source_lang,
            config.project.target_lang,
        )
        if offline and getattr(provider, "requires_network", False):
            raise ProviderUnavailableError(
                f"El proveedor {provider.id} requiere red y se pidió --offline"
            )
        providers.append(provider)

    tm_provider = TMProvider(
        {"fuzzy_threshold": config.chain.fuzzy_threshold},
        glossary,
        tm=project.tm,
    )
    return providers, tm_provider




_ENGLISH_STOPWORDS = {
    "the", "and", "you", "your", "to", "of", "is", "in", "that", "it",
    "for", "on", "with", "as", "this", "be", "are", "was", "but", "not",
    "have", "my", "me", "i", "we", "they", "he", "she", "will", "would",
    "can", "could", "should", "there", "here", "what", "when", "where",
}
_SPANISH_STOPWORDS = {
    "el", "la", "de", "que", "y", "en", "un", "una", "es", "por",
    "para", "con", "no", "se", "lo", "como", "más", "pero", "sus", "le",
    "ya", "este", "esta", "mi", "tu", "te", "al", "del", "los", "las",
}


def _looks_untranslated(unit: TranslationUnit) -> bool:
    """Heurística conservadora para detectar texto que sigue en inglés."""
    target = (unit.target or "").strip()
    source = (unit.source or "").strip()
    if not target:
        return bool(source)
    words = set(re.findall(r"[a-záéíóúüñ]+", target.lower()))
    if not words:
        return False
    english = len(words & _ENGLISH_STOPWORDS)
    spanish = len(words & _SPANISH_STOPWORDS)
    if target == source:
        return len(words) >= 2 and english >= 1
    return english >= 2 and english > spanish


def translate(
    project: Project,
    *,
    chain: Sequence[str] | None = None,
    force: bool = False,
    offline: bool = False,
    opus_variant: str | None = None,
    performance: str | None = None,
) -> TranslateReport:
    """Traduce units.json y guarda checkpoint + TM tras cada lote."""
    units = project.load_units()
    config = project.config
    order = list(chain or config.chain.order)
    if not order:
        raise ProviderUnavailableError("la cadena de proveedores está vacía")

    providers, tm_recorder = build_providers(
        project,
        order,
        offline=offline,
        opus_variant=opus_variant,
        performance=performance,
    )
    provider_chain = ProviderChain(
        providers,
        order=[provider.id for provider in providers],
        fuzzy_threshold=config.chain.fuzzy_threshold,
        batch_size=config.chain.batch_size,
        max_workers=config.chain.max_workers,
        glossary=project.load_glossary(),
    )
    engine_id = project.engine_id

    def checkpoint(all_units: list[TranslationUnit], _number: int) -> None:
        project.save_units(all_units, engine=engine_id)
        tm_recorder.record(
            all_units,
            config.project.source_lang,
            config.project.target_lang,
            project=config.project.name,
        )

    translated = provider_chain.translate(
        units,
        config.project.source_lang,
        config.project.target_lang,
        force=force,
        checkpoint=checkpoint,
    )
    warnings = list(provider_chain.warnings)
    suspicious = sum(1 for unit in translated if _looks_untranslated(unit))
    if suspicious:
        warnings.append(
            f"calidad: {suspicious} unidades podrían seguir en inglés o sin "
            "traducir; revisa con `review` o reintenta con otro proveedor"
        )
    return TranslateReport(units=translated, warnings=warnings)


def review_import(
    project: Project,
    rows: Iterable[Mapping[str, Any]],
) -> ImportReport:
    """Aplica filas de revisión y persiste unidades y TM humana."""
    units = project.load_units()
    provider = ManualProvider({}, project.load_glossary())
    report = provider.apply_import(
        units,
        list(rows),
        tm=project.tm,
        src_lang=project.config.project.source_lang,
        tgt_lang=project.config.project.target_lang,
    )
    project.save_units(units, engine=project.engine_id)
    return report


def inject(
    project: Project,
    *,
    sdk: Path | str | None = None,
    overwrite: bool = False,
    dry_run: bool = False,
    set_default_language: bool = False,
    publish_language: str | None = None,
    alias_language: str | None = None,
    timeout: float | None = None,
) -> InjectionReport:
    """Inyecta las unidades actuales con el plugin de motor."""
    units = project.load_units()
    engine, _ = _engine_for(project)
    options = _engine_opts(
        project,
        engine,
        {
            "sdk": sdk,
            "overwrite": overwrite,
            "dry_run": dry_run,
            "set_default_language": set_default_language,
            "publish_language": publish_language,
            "alias_language": alias_language,
            "timeout": timeout,
        },
    )
    return engine.inject(project.game_path, units, project.workspace, options)
