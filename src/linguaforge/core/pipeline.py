"""Orquestación del pipeline: extract, translate, revisión e inject."""

from __future__ import annotations

import inspect
import logging
import os
import re
import time
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from linguaforge import platform as portability
from linguaforge.core.config import Config
from linguaforge.core.errors import (
    EngineNotFoundError,
    GlossaryError,
    LinguaForgeError,
    ProviderUnavailableError,
)
from linguaforge.core.glossary import Glossary
from linguaforge.core.performance import resolve_profile
from linguaforge.core.models import (
    DetectionResult,
    ExtractionResult,
    InjectionReport,
    TranslationUnit,
    UnitStatus,
)
from linguaforge.core.plugin_loader import (
    discover_engine_plugins,
    discover_provider_classes,
    select_engine,
)
from linguaforge.core.project import Project
from linguaforge.core.provider_chain import ProviderChain
from linguaforge.core.translation_memory import TMEntry, TranslationMemory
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

logger = logging.getLogger("linguaforge.pipeline")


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


def merge_extracted_units(
    previous: Sequence[TranslationUnit],
    extracted: Sequence[TranslationUnit],
) -> tuple[list[TranslationUnit], int]:
    """Fusiona una extracción nueva con las traducciones ya guardadas.

    Conserva ``target``/``status``/``provider``/``confidence``/``notes`` de
    las unidades previas cuyo ``id`` y texto de origen sigan coincidiendo.
    Para cadenas también acepta coincidencia por ``source`` y ``mt_source``.
    Las unidades nuevas o con texto cambiado quedan como ``PENDING``.
    """
    by_id: dict[str, TranslationUnit] = {unit.id: unit for unit in previous}
    strings: dict[tuple[str, str], TranslationUnit] = {}
    for unit in previous:
        if unit.kind == "string":
            strings.setdefault((unit.source, unit.mt_source or ""), unit)

    merged: list[TranslationUnit] = []
    preserved = 0
    for new in extracted:
        candidate = by_id.get(new.id)
        if candidate is None and new.kind == "string":
            candidate = strings.get((new.source, new.mt_source or ""))
        if (
            candidate is not None
            and candidate.source == new.source
            and (candidate.mt_source or "") == (new.mt_source or "")
            and candidate.target is not None
            and candidate.status
            not in {UnitStatus.PENDING, UnitStatus.ERROR}
        ):
            new.target = candidate.target
            new.status = candidate.status
            new.provider = candidate.provider
            new.confidence = candidate.confidence
            new.notes = candidate.notes
            preserved += 1
        merged.append(new)
    return merged, preserved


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
            "config_path": project.config_path,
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
    previous: list[TranslationUnit] = []
    try:
        previous = project.load_units()
    except LinguaForgeError:
        previous = []
    result = engine.extract(project.game_path, project.workspace, options)
    merged, preserved = merge_extracted_units(previous, result.units)
    result.units = merged
    if preserved:
        result.warnings.append(
            f"extracción: {preserved} traducciones previas conservadas"
        )
    project.save_units(result.units, engine=engine.id)
    return result


def shared_enabled(project: Project, explicit: bool | None = None) -> bool:
    """Decide si se usa la TM/glosario compartidos entre proyectos."""
    if explicit is not None:
        return bool(explicit)
    raw = (
        os.environ.get("LF_SHARED")
        or os.environ.get("LINGUAFORGE_SHARED", "")
    ).strip().lower()
    if raw:
        return raw in {"1", "true", "yes", "si", "sí", "on"}
    return bool(getattr(project.config.chain, "shared_memory", False))


def effective_glossary(project: Project, shared: bool = False) -> Glossary:
    """Glosario del proyecto más, si se pide, el glosario compartido."""
    glossary = project.load_glossary()
    if not shared:
        return glossary
    path = portability.shared_glossary_path()
    if not path.is_file():
        return glossary
    try:
        shared_glossary = Glossary.load(path)
    except (GlossaryError, OSError) as exc:
        logger.warning("glosario compartido ignorado: %s", exc)
        return glossary
    for entry in shared_glossary.entries:
        glossary.entries.append(entry)
    return glossary


def _shared_tm(project: Project, shared: bool) -> TranslationMemory | None:
    if not shared:
        return None
    return project.shared_tm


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
    shared_tm: TranslationMemory | None = None,
) -> TranslationProvider:
    kwargs: dict[str, Any] = {}
    parameters = inspect.signature(provider_class.__init__).parameters
    if "tm" in parameters:
        kwargs["tm"] = project.tm
    if "shared_tm" in parameters:
        kwargs["shared_tm"] = shared_tm
    if "src_lang" in parameters:
        kwargs["src_lang"] = src_lang
    if "tgt_lang" in parameters:
        kwargs["tgt_lang"] = tgt_lang
    return provider_class(config, glossary, **kwargs)


def _effective_source_lang(
    units: Sequence[TranslationUnit],
    configured: str,
) -> str:
    if configured != "en" or not units:
        return configured
    eligible = [
        unit
        for unit in units
        if unit.target is None
        or unit.status in {UnitStatus.PENDING, UnitStatus.ERROR}
    ]
    texts = [
        (unit.mt_source or unit.source or "").strip()
        for unit in eligible
        if (unit.mt_source or unit.source or "").strip()
    ]
    if len(texts) < 5:
        return configured
    cyrillic = sum(
        1 for text in texts if re.search(r"[\u0400-\u04FF]", text)
    )
    if cyrillic / len(texts) >= 0.2:
        return "ru"
    return configured


def build_providers(
    project: Project,
    order: Sequence[str],
    *,
    offline: bool = False,
    opus_variant: str | None = None,
    performance: str | None = None,
    shared: bool | None = None,
    src_lang: str | None = None,
) -> tuple[list[TranslationProvider], TMProvider]:
    """Construye la cadena y el registrador de TM."""
    config: Config = project.config
    source_lang = src_lang or config.project.source_lang
    use_shared = shared_enabled(project, shared)
    glossary = effective_glossary(project, use_shared)
    shared_tm = _shared_tm(project, use_shared)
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
                if (source_lang, config.project.target_lang) == ("ru", "es"):
                    options["variant"] = "ru"
                elif (
                    (source_lang, config.project.target_lang) == ("en", "es")
                    and opus_variant == "ru"
                ):
                    options["variant"] = "auto"
                else:
                    options["variant"] = opus_variant
            profile_options = resolve_profile(performance)
            profile_options.pop("chain_batch_size", None)
            profile_options.pop("adaptive_batches", None)
            options.update(profile_options)
        provider = _instantiate_provider(
            provider_class,
            options,
            glossary,
            project,
            source_lang,
            config.project.target_lang,
            shared_tm=shared_tm,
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
        shared_tm=shared_tm,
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
    source = (unit.mt_source or unit.source or "").strip()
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




def _dedupe_translation_units(
    units: list[TranslationUnit],
    *,
    force: bool,
) -> tuple[list[TranslationUnit], list[tuple[TranslationUnit, TranslationUnit]]]:
    """Agrupa diálogos idénticos del mismo hablante.

    Las cadenas de interfaz ya comparten id por hash; los diálogos no. Se
    conserva el contexto del representante y se copia el resultado a los
    duplicados. No se agrupan hablantes distintos.
    """
    representatives: list[TranslationUnit] = []
    aliases: list[tuple[TranslationUnit, TranslationUnit]] = []
    seen: dict[tuple[str, str | None, str], TranslationUnit] = {}
    for unit in units:
        eligible = force or unit.status in {UnitStatus.PENDING, UnitStatus.ERROR}
        if not eligible or unit.kind != "dialogue" or not unit.source.strip():
            representatives.append(unit)
            continue
        key = (unit.source, unit.speaker, unit.context_prev or "")
        representative = seen.get(key)
        if representative is None:
            seen[key] = unit
            representatives.append(unit)
        else:
            aliases.append((unit, representative))
    return representatives, aliases


def translate(
    project: Project,
    *,
    chain: Sequence[str] | None = None,
    force: bool = False,
    offline: bool = False,
    opus_variant: str | None = None,
    performance: str | None = None,
    shared: bool | None = None,
) -> TranslateReport:
    """Traduce units.json y guarda checkpoint + TM tras cada lote."""
    units = project.load_units()
    config = project.config
    effective_src = _effective_source_lang(units, config.project.source_lang)
    order = list(chain or config.chain.order)
    if not order:
        raise ProviderUnavailableError("la cadena de proveedores está vacía")

    use_shared = shared_enabled(project, shared)
    providers, tm_recorder = build_providers(
        project,
        order,
        offline=offline,
        opus_variant=opus_variant,
        performance=performance,
        shared=use_shared,
        src_lang=effective_src,
    )
    profile_config = resolve_profile(performance)
    batch_size = int(
        profile_config.get("chain_batch_size", config.chain.batch_size)
    )
    adaptive_batches = bool(profile_config.get("adaptive_batches", False))
    provider_chain = ProviderChain(
        providers,
        order=[provider.id for provider in providers],
        fuzzy_threshold=config.chain.fuzzy_threshold,
        batch_size=batch_size,
        max_workers=config.chain.max_workers,
        glossary=effective_glossary(project, use_shared),
        adaptive_batches=adaptive_batches,
    )
    representatives, aliases = _dedupe_translation_units(units, force=force)
    engine_id = project.engine_id
    recorded: set[tuple[str, str]] = set()
    last_save = 0.0

    def checkpoint_batch(
        all_units: list[TranslationUnit],
        _number: int,
        batch: list[TranslationUnit],
    ) -> None:
        """Guarda TM solo de lo nuevo y limita el JSON a ~1,5 s.

        Antes se reserializaba todo `units.json` y se recorrían todas las
        unidades para TM en cada lote de 32; con 70 000 unidades eso era
        O(n²). El checkpoint por lote se mantiene, pero el trabajo pesado se
        reparte.
        """
        nonlocal last_save
        pending_tm: list[TranslationUnit] = []
        for unit in batch:
            if unit.target is None:
                continue
            if unit.status not in {UnitStatus.MT, UnitStatus.REVIEWED}:
                continue
            key = (unit.id, unit.target)
            if key in recorded:
                continue
            recorded.add(key)
            pending_tm.append(unit)
        if pending_tm:
            tm_recorder.record(
                pending_tm,
                effective_src,
                config.project.target_lang,
                project=config.project.name,
            )
        batch_ids = {unit.id for unit in batch}
        for duplicate, representative in aliases:
            if representative.id in batch_ids and representative.target is not None:
                duplicate.target = representative.target
                duplicate.status = representative.status
                duplicate.provider = representative.provider
                duplicate.confidence = representative.confidence
        now = time.monotonic()
        if _number == 1 or now - last_save >= 1.5:
            project.save_units(units, engine=engine_id)
            last_save = now

    translated = provider_chain.translate(
        representatives,
        effective_src,
        config.project.target_lang,
        force=force,
        checkpoint_batch=checkpoint_batch,
    )
    for duplicate, representative in aliases:
        if representative.target is not None:
            duplicate.target = representative.target
            duplicate.status = representative.status
            duplicate.provider = representative.provider
            duplicate.confidence = representative.confidence
    project.save_units(units, engine=engine_id)
    warnings = list(provider_chain.warnings)
    if effective_src != config.project.source_lang:
        warnings.append(
            f"idioma fuente detectado automáticamente: {effective_src}"
        )
    if aliases:
        warnings.append(
            f"deduplicadas: {len(aliases)} líneas repetidas del mismo hablante"
        )
    suspicious = sum(1 for unit in units if _looks_untranslated(unit))
    if suspicious:
        warnings.append(
            f"calidad: {suspicious} unidades podrían seguir en inglés o sin "
            "traducir; revisa con `review` o reintenta con otro proveedor"
        )
    return TranslateReport(units=units, warnings=warnings)


def review_import(
    project: Project,
    rows: Iterable[Mapping[str, Any]],
    *,
    mark_unchanged: bool = False,
    shared: bool | None = None,
) -> ImportReport:
    """Aplica filas de revisión y persiste unidades y TM humana."""
    units = project.load_units()
    use_shared = shared_enabled(project, shared)
    provider = ManualProvider({}, effective_glossary(project, use_shared))
    report = provider.apply_import(
        units,
        list(rows),
        tm=project.tm,
        src_lang=project.config.project.source_lang,
        tgt_lang=project.config.project.target_lang,
        mark_unchanged=mark_unchanged,
    )
    if use_shared and report.updated:
        updated = set(report.updated)
        shared_tm = project.shared_tm
        entries = [
            TMEntry(
                source=unit.mt_source or unit.source,
                target=unit.target or "",
                src_lang=project.config.project.source_lang,
                tgt_lang=project.config.project.target_lang,
                quality="human",
                project=project.config.project.name,
            )
            for unit in units
            if unit.id in updated and unit.target is not None
        ]
        if entries:
            shared_tm.add_many(entries)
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
    capture: bool = False,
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
            "capture": True if capture else None,
        },
    )
    return engine.inject(project.game_path, units, project.workspace, options)
