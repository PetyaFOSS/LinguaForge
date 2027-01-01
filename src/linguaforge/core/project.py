"""Estructura y persistencia de un proyecto LinguaForge."""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterable

from linguaforge import platform as portability
from linguaforge.core.config import Config, load_config
from linguaforge.core.errors import UnitsFileError
from linguaforge.core.glossary import Glossary, load_seed_glossary
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.translation_memory import TranslationMemory

SCHEMA_VERSION = 1


def _toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(
        f".{path.name}.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    )
    try:
        temporary.write_text(text, encoding="utf-8", newline="")
        portability.atomic_replace(temporary, path)
    finally:
        try:
            if temporary.exists():
                temporary.unlink(missing_ok=True)
        except OSError:
            pass


def _toml_value(value: Any) -> str:
    if isinstance(value, str):
        return _toml_string(value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    raise TypeError(f"valor TOML no soportado: {type(value).__name__}")


def _config_text(
    name: str,
    game_path: str,
    src: str,
    tgt: str,
    engine: str,
    engine_options: dict[str, dict[str, Any]] | None,
) -> str:
    lines = [
        "[project]",
        f"name = {_toml_string(name)}",
        f"engine = {_toml_string(engine)}",
        f"source_lang = {_toml_string(src)}",
        f"target_lang = {_toml_string(tgt)}",
        f"game_path = {_toml_string(game_path)}",
        "",
        "[chain]",
        'order = ["glossary", "tm", "argos", "manual"]',
        "fuzzy_threshold = 0.85",
        "fuzzy_max_candidates = 2000",
        "batch_size = 32",
        "max_workers = 1",
        "",
        "[providers.argos]",
        "enabled = true",
    ]
    for engine_id, options in (engine_options or {}).items():
        lines.append("")
        lines.append(f"[engine.{engine_id}]")
        for key, value in options.items():
            lines.append(f"{key} = {_toml_value(value)}")
    return "\n".join(lines) + "\n"


class Project:
    """Proyecto con configuración, unidades, TM, glosario y workspace."""

    def __init__(self, path: Path, config: Config) -> None:
        self.path = path
        self.config = config
        self._tm: TranslationMemory | None = None
        self._shared_tm: TranslationMemory | None = None
        self._units_engine: str | None = None

    @classmethod
    def create(
        cls,
        directory: Path | str,
        game_path: Path | str,
        src: str = "en",
        tgt: str = "es",
        engine: str = "auto",
        engine_options: dict[str, dict[str, Any]] | None = None,
    ) -> Project:
        """Crea un proyecto con todos sus archivos iniciales."""
        root = Path(directory)
        root.mkdir(parents=True, exist_ok=True)
        (root / "workspace").mkdir(exist_ok=True)

        game = Path(game_path).expanduser()
        if not game.is_absolute():
            game = game.resolve()

        config_text = _config_text(
            root.name,
            str(game),
            src,
            tgt,
            engine,
            engine_options,
        )
        _atomic_write(root / "linguaforge.toml", config_text)

        seed = load_seed_glossary()
        _atomic_write(root / "glossary.csv", seed.to_csv_text())

        memory = TranslationMemory(root / "tm.sqlite", src, tgt)
        memory.close()

        project = cls(root, load_config(root / "linguaforge.toml"))
        project.save_units([], engine=engine)
        return project

    @classmethod
    def load(cls, directory: Path | str) -> Project:
        """Carga un proyecto existente."""
        root = Path(directory)
        return cls(root, load_config(root / "linguaforge.toml"))


    @property
    def config_path(self) -> Path:
        return self.path / "linguaforge.toml"

    @property
    def units_path(self) -> Path:
        return self.path / "units.json"

    @property
    def tm_path(self) -> Path:
        return self.path / "tm.sqlite"

    @property
    def glossary_path(self) -> Path:
        return self.path / "glossary.csv"

    @property
    def workspace(self) -> Path:
        return self.path / "workspace"

    @property
    def game_path(self) -> Path:
        raw = Path(self.config.project.game_path).expanduser()
        if not raw.is_absolute():
            raw = self.path / raw
        return raw

    @property
    def engine_id(self) -> str:
        """Motor leído de units.json o, si no, el configurado."""
        return self._units_engine or self.config.project.engine


    @property
    def tm(self) -> TranslationMemory:
        """Una sola conexión por proceso, usada desde el hilo principal."""
        if self._tm is None:
            self._tm = TranslationMemory(
                self.tm_path,
                self.config.project.source_lang,
                self.config.project.target_lang,
            )
            self._tm.default_max_candidates = (
                self.config.chain.fuzzy_max_candidates
            )
        return self._tm

    @property
    def shared_tm(self) -> TranslationMemory:
        """TM compartida entre proyectos; se abre solo si se solicita."""
        if self._shared_tm is None:
            self._shared_tm = TranslationMemory(
                portability.shared_tm_path(),
                self.config.project.source_lang,
                self.config.project.target_lang,
            )
            self._shared_tm.default_max_candidates = (
                self.config.chain.fuzzy_max_candidates
            )
        return self._shared_tm

    @property
    def shared_glossary_path(self) -> Path:
        return portability.shared_glossary_path()

    def close(self) -> None:
        if self._tm is not None:
            self._tm.close()
            self._tm = None
        if self._shared_tm is not None:
            self._shared_tm.close()
            self._shared_tm = None

    def __enter__(self) -> Project:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


    def load_glossary(self) -> Glossary:
        return Glossary.load(self.glossary_path)


    def load_units(self) -> list[TranslationUnit]:
        """Carga units.json validando el esquema."""
        if not self.units_path.is_file():
            raise UnitsFileError(f"No existe {self.units_path}")
        try:
            data = json.loads(self.units_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise UnitsFileError(f"units.json inválido: {exc}") from exc

        if not isinstance(data, dict) or data.get("schema") != SCHEMA_VERSION:
            raise UnitsFileError(
                "units.json tiene un esquema no soportado; se esperaba schema 1"
            )

        raw_units = data.get("units")
        if not isinstance(raw_units, list):
            raise UnitsFileError("units.json no contiene una lista 'units'")

        self._units_engine = (
            str(data["engine"]) if data.get("engine") is not None else None
        )
        units: list[TranslationUnit] = []
        for item in raw_units:
            if not isinstance(item, dict):
                raise UnitsFileError("units.json contiene una unidad inválida")
            try:
                status = UnitStatus(str(item.get("status", "pending")))
            except ValueError as exc:
                raise UnitsFileError(
                    f"estado inválido en la unidad {item.get('id')!r}"
                ) from exc
            try:
                units.append(
                    TranslationUnit(
                        id=str(item["id"]),
                        source=str(item["source"]),
                        mt_source=(
                            str(item["mt_source"])
                            if item.get("mt_source") is not None
                            else None
                        ),
                        target=(
                            str(item["target"])
                            if item.get("target") is not None
                            else None
                        ),
                        status=status,
                        provider=item.get("provider"),
                        kind=str(item.get("kind", "dialogue")),
                        speaker=item.get("speaker"),
                        context_prev=item.get("context_prev"),
                        context_next=item.get("context_next"),
                        origin=item.get("origin"),
                        notes=item.get("notes"),
                        confidence=float(item.get("confidence", 0.0)),
                    )
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise UnitsFileError(
                    f"unidad inválida en units.json: {exc}"
                ) from exc
        return units

    def save_units(
        self,
        units: Iterable[TranslationUnit],
        engine: str | None = None,
    ) -> None:
        """Escribe units.json de forma atómica."""
        payload = {
            "schema": SCHEMA_VERSION,
            "engine": engine or self._units_engine or self.config.project.engine,
            "source_lang": self.config.project.source_lang,
            "target_lang": self.config.project.target_lang,
            "units": [
                {
                    **asdict(unit),
                    "status": (
                        unit.status.value
                        if isinstance(unit.status, UnitStatus)
                        else unit.status
                    ),
                }
                for unit in units
            ],
        }
        self._units_engine = str(payload["engine"])
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        _atomic_write(self.units_path, text)
