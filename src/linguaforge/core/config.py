"""Carga y validación de `linguaforge.toml`."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from linguaforge.core.errors import ConfigError

DEFAULT_CHAIN_ORDER = ("glossary", "tm", "argos", "manual")
DEFAULT_FUZZY_THRESHOLD = 0.85
DEFAULT_BATCH_SIZE = 32
DEFAULT_MAX_WORKERS = 1
DEFAULT_ENGINE = "auto"
DEFAULT_SOURCE_LANG = "en"
DEFAULT_TARGET_LANG = "es"


@dataclass(slots=True)
class ProjectSection:
    """Sección `[project]`."""

    name: str
    game_path: str
    engine: str = DEFAULT_ENGINE
    source_lang: str = DEFAULT_SOURCE_LANG
    target_lang: str = DEFAULT_TARGET_LANG


@dataclass(slots=True)
class ChainSection:
    """Sección `[chain]`."""

    order: list[str] = field(default_factory=lambda: list(DEFAULT_CHAIN_ORDER))
    fuzzy_threshold: float = DEFAULT_FUZZY_THRESHOLD
    fuzzy_max_candidates: int = 2000
    batch_size: int = DEFAULT_BATCH_SIZE
    max_workers: int = DEFAULT_MAX_WORKERS
    shared_memory: bool = False


@dataclass(slots=True)
class ProviderSection:
    """Una sección `[providers.<id>]`."""

    name: str
    enabled: bool = True
    options: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Config:
    """Configuración validada de un proyecto."""

    path: Path
    project: ProjectSection
    chain: ChainSection
    engine_options: dict[str, dict[str, Any]] = field(default_factory=dict)
    providers: dict[str, ProviderSection] = field(default_factory=dict)


def _require_table(value: Any, key: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ConfigError(f"{key} debe ser una tabla")
    return value


def _get_string(
    table: dict[str, Any],
    key: str,
    default: str | None = None,
    *,
    required: bool = False,
    path: str | None = None,
) -> str:
    label = path or key
    value = table.get(key, default)
    if value is None:
        raise ConfigError(f"{label} es obligatorio y debe ser texto no vacío")
    if not isinstance(value, str) or (required and not value.strip()):
        raise ConfigError(f"{label} debe ser texto no vacío")
    return value


def _get_bool(
    table: dict[str, Any],
    key: str,
    default: bool,
    *,
    path: str | None = None,
) -> bool:
    label = path or key
    value = table.get(key, default)
    if not isinstance(value, bool):
        raise ConfigError(f"{label} debe ser booleano")
    return value


def _get_int(
    table: dict[str, Any],
    key: str,
    default: int,
    minimum: int,
    *,
    path: str | None = None,
) -> int:
    label = path or key
    value = table.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{label} debe ser entero >= {minimum}")
    if value < minimum:
        raise ConfigError(f"{label} debe ser entero >= {minimum}")
    return value


def _get_threshold(
    table: dict[str, Any],
    key: str,
    default: float,
    *,
    path: str | None = None,
) -> float:
    label = path or key
    value = table.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{label} debe ser número entre 0 y 1")
    number = float(value)
    if not 0.0 <= number <= 1.0:
        raise ConfigError(f"{label} debe ser número entre 0 y 1")
    return number


def _parse_project(data: dict[str, Any]) -> ProjectSection:
    table = _require_table(data.get("project", {}), "project")
    return ProjectSection(
        name=_get_string(
            table, "name", required=True, path="project.name"
        ),
        game_path=_get_string(
            table, "game_path", required=True, path="project.game_path"
        ),
        engine=_get_string(
            table, "engine", DEFAULT_ENGINE, path="project.engine"
        ),
        source_lang=_get_string(
            table, "source_lang", DEFAULT_SOURCE_LANG, path="project.source_lang"
        ),
        target_lang=_get_string(
            table, "target_lang", DEFAULT_TARGET_LANG, path="project.target_lang"
        ),
    )


def _parse_chain(data: dict[str, Any]) -> ChainSection:
    table = _require_table(data.get("chain", {}), "chain")

    raw_order = table.get("order", list(DEFAULT_CHAIN_ORDER))
    if not isinstance(raw_order, list) or not all(
        isinstance(item, str) and item.strip() for item in raw_order
    ):
        raise ConfigError("chain.order debe ser una lista de identificadores")
    order = [item.strip() for item in raw_order]
    if not order:
        raise ConfigError("chain.order no puede estar vacío")

    return ChainSection(
        order=order,
        fuzzy_threshold=_get_threshold(
            table,
            "fuzzy_threshold",
            DEFAULT_FUZZY_THRESHOLD,
            path="chain.fuzzy_threshold",
        ),
        fuzzy_max_candidates=_get_int(
            table,
            "fuzzy_max_candidates",
            2000,
            0,
            path="chain.fuzzy_max_candidates",
        ),
        batch_size=_get_int(
            table,
            "batch_size",
            DEFAULT_BATCH_SIZE,
            1,
            path="chain.batch_size",
        ),
        max_workers=_get_int(
            table,
            "max_workers",
            DEFAULT_MAX_WORKERS,
            1,
            path="chain.max_workers",
        ),
        shared_memory=_get_bool(
            table,
            "shared",
            False,
            path="chain.shared",
        ),
    )


def _parse_engines(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    table = _require_table(data.get("engine", {}), "engine")
    options: dict[str, dict[str, Any]] = {}
    for engine_id, value in table.items():
        options[engine_id] = _require_table(value, f"engine.{engine_id}")
    return options


def _parse_providers(data: dict[str, Any]) -> dict[str, ProviderSection]:
    table = _require_table(data.get("providers", {}), "providers")
    providers: dict[str, ProviderSection] = {}
    for provider_id, value in table.items():
        section = _require_table(value, f"providers.{provider_id}")
        enabled = _get_bool(
            section,
            "enabled",
            True,
            path=f"providers.{provider_id}.enabled",
        )
        options = {
            key: item
            for key, item in section.items()
            if key != "enabled"
        }
        providers[provider_id] = ProviderSection(
            name=provider_id,
            enabled=enabled,
            options=options,
        )
    return providers


def load_config(path: Path | str) -> Config:
    """Carga y valida un archivo TOML de configuración."""
    config_path = Path(path)
    try:
        text = config_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ConfigError(f"No se pudo leer {config_path}: {exc}") from exc

    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"TOML inválido en {config_path}: {exc}") from exc

    return Config(
        path=config_path,
        project=_parse_project(data),
        chain=_parse_chain(data),
        engine_options=_parse_engines(data),
        providers=_parse_providers(data),
    )


def load_project_config(project_dir: Path | str) -> Config:
    """Carga `linguaforge.toml` dentro del directorio de un proyecto."""
    return load_config(Path(project_dir) / "linguaforge.toml")
