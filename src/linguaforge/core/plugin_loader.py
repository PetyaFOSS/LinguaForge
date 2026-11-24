"""Descubrimiento de plugins por entry points y carpeta local."""

from __future__ import annotations

import hashlib
import importlib.util
import inspect
import logging
import os
import sys
from collections.abc import Iterable
from importlib import metadata
from pathlib import Path
from types import ModuleType
from typing import Callable

from linguaforge import API_VERSION
from linguaforge.core.errors import EngineNotFoundError, PluginApiError
from linguaforge.core.models import DetectionResult
from linguaforge.engines.base import EnginePlugin
from linguaforge.providers.base import TranslationProvider

ENGINE_GROUP = "linguaforge.engines"
PROVIDER_GROUP = "linguaforge.providers"


def default_plugin_dir() -> Path:
    """Carpeta de plugins del usuario para Linux/macOS o Windows."""
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    else:
        config_home = os.environ.get("XDG_CONFIG_HOME")
        base = Path(config_home) if config_home else Path.home() / ".config"
    return base / "linguaforge" / "plugins"


def _iter_entry_points(group: str) -> Iterable[metadata.EntryPoint]:
    entry_points = metadata.entry_points()
    if hasattr(entry_points, "select"):
        return entry_points.select(group=group)
    return entry_points.get(group, ())  # type: ignore[attr-defined]


def _load_module(path: Path) -> ModuleType:
    digest = hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:12]
    module_name = f"_linguaforge_plugin_{path.stem}_{digest}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"no se pudo cargar el plugin {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    return module


def _validate_api(cls: type, warn: Callable[[str], None]) -> bool:
    declared = getattr(cls, "api_version", API_VERSION)
    if declared != API_VERSION:
        raise PluginApiError(
            f"plugin {cls.__name__!r}: api_version {declared!r} "
            f"no es compatible con LinguaForge (se requiere {API_VERSION})"
        )
    plugin_id = getattr(cls, "id", "")
    if not isinstance(plugin_id, str) or not plugin_id.strip():
        warn(f"plugin {cls.__name__!r} sin atributo id; se ignora")
        return False
    return True


def _classes_in_module(
    module: ModuleType,
    base: type,
) -> list[type]:
    classes: list[type] = []
    for _, candidate in inspect.getmembers(module, inspect.isclass):
        if candidate is base:
            continue
        if not issubclass(candidate, base):
            continue
        if candidate.__module__ != module.__name__:
            continue
        if inspect.isabstract(candidate):
            continue
        classes.append(candidate)
    return classes


def _discover(
    group: str,
    base: type,
    plugin_dir: Path | None,
    warn: Callable[[str], None],
) -> list[type]:
    classes: list[type] = []

    for entry_point in _iter_entry_points(group):
        try:
            loaded = entry_point.load()
        except Exception as exc:
            warn(f"entry point {entry_point.name!r}: no se pudo cargar: {exc}")
            continue
        if not inspect.isclass(loaded):
            warn(
                f"entry point {entry_point.name!r}: debe exportar una clase, "
                f"no {type(loaded).__name__}"
            )
            continue
        if not issubclass(loaded, base):
            warn(
                f"entry point {entry_point.name!r}: {loaded.__name__!r} "
                f"no hereda de {base.__name__}"
            )
            continue
        classes.append(loaded)

    if plugin_dir is not None:
        directories = [plugin_dir]
    else:
        candidate = default_plugin_dir()
        directories = [candidate] if candidate.is_dir() else []

    for directory in directories:
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*.py")):
            if path.name.startswith("_"):
                continue
            try:
                module = _load_module(path)
            except Exception as exc:
                warn(f"plugin local {path.name}: no se pudo importar: {exc}")
                continue
            classes.extend(_classes_in_module(module, base))

    valid: list[type] = []
    for cls in classes:
        try:
            if _validate_api(cls, warn):
                valid.append(cls)
        except PluginApiError:
            raise
    return valid


def discover_engine_plugins(
    plugin_dir: Path | None = None,
    *,
    warn: Callable[[str], None] | None = None,
) -> list[EnginePlugin]:
    """Descubre e instancia plugins de motor válidos."""
    warning = warn or logging.getLogger("linguaforge.plugin_loader").warning
    engines: list[EnginePlugin] = []
    seen: set[str] = set()

    for cls in _discover(ENGINE_GROUP, EnginePlugin, plugin_dir, warning):
        try:
            engine = cls()
        except Exception as exc:
            warning(f"motor {cls.__name__!r}: no se pudo instanciar: {exc}")
            continue
        if engine.id in seen:
            raise PluginApiError(f"motor duplicado: {engine.id!r}")
        seen.add(engine.id)
        engines.append(engine)
    return engines


def discover_provider_classes(
    plugin_dir: Path | None = None,
    *,
    warn: Callable[[str], None] | None = None,
) -> list[type[TranslationProvider]]:
    """Descubre clases de proveedores válidas (sin instanciarlas)."""
    warning = warn or logging.getLogger("linguaforge.plugin_loader").warning
    providers: list[type[TranslationProvider]] = []
    seen: set[str] = set()

    for cls in _discover(PROVIDER_GROUP, TranslationProvider, plugin_dir, warning):
        provider_id = getattr(cls, "id", "")
        if provider_id in seen:
            raise PluginApiError(f"proveedor duplicado: {provider_id!r}")
        seen.add(provider_id)
        providers.append(cls)
    return providers


def select_engine(
    path: Path,
    engines: Iterable[EnginePlugin],
    *,
    minimum_confidence: float = 0.5,
    warn: Callable[[str], None] | None = None,
) -> tuple[EnginePlugin, DetectionResult]:
    """Elige el motor con mayor confianza o lanza `EngineNotFoundError`."""
    warning = warn or logging.getLogger("linguaforge.plugin_loader").warning
    best: tuple[EnginePlugin, DetectionResult] | None = None

    for engine in engines:
        try:
            detected = engine.detect(path)
        except Exception as exc:
            warning(f"motor {engine.id!r}: detección falló: {exc}")
            continue
        if detected.engine_id is None:
            continue
        if best is None or detected.confidence > best[1].confidence:
            best = (engine, detected)

    if best is None or best[1].confidence < minimum_confidence:
        raise EngineNotFoundError(f"motor no reconocido: {path}")
    return best
