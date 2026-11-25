"""Descubrimiento de plugins locales y selección de motor."""

from __future__ import annotations

from pathlib import Path

import pytest

from linguaforge.core.errors import EngineNotFoundError, PluginApiError
from linguaforge.core.plugin_loader import (
    discover_engine_plugins,
    discover_provider_classes,
    select_engine,
)

ENGINE_SOURCE = '''
from pathlib import Path

from linguaforge.core.models import DetectionResult, ExtractionResult, InjectionReport
from linguaforge.engines.base import EnginePlugin


class DemoEngine(EnginePlugin):
    id = "demo"
    name = "Demo"
    version = "0.1"
    api_version = 1

    def detect(self, path: Path) -> DetectionResult:
        found = path.exists()
        return DetectionResult("demo" if found else None, 0.9 if found else 0.0)

    def extract(self, path, workspace, opts):
        return ExtractionResult(units=[])

    def inject(self, path, units, workspace, opts):
        return InjectionReport(written_files=[])


class OtherEngine(DemoEngine):
    id = "other"
    name = "Other"

    def detect(self, path: Path) -> DetectionResult:
        return DetectionResult("other", 0.4)
'''

BAD_API_SOURCE = '''
from linguaforge.core.models import DetectionResult, ExtractionResult, InjectionReport
from linguaforge.engines.base import EnginePlugin


class BadEngine(EnginePlugin):
    id = "bad"
    name = "Bad"
    version = "0.1"
    api_version = 2

    def detect(self, path):
        return DetectionResult(None, 0.0)

    def extract(self, path, workspace, opts):
        return ExtractionResult(units=[])

    def inject(self, path, units, workspace, opts):
        return InjectionReport(written_files=[])
'''

PROVIDER_SOURCE = '''
from linguaforge.core.models import ProviderResult
from linguaforge.providers.base import TranslationProvider


class DemoProvider(TranslationProvider):
    id = "demo_provider"

    def is_available(self):
        return True, ""

    def supports(self, src_lang, tgt_lang):
        return True

    def translate_batch(self, units, src_lang, tgt_lang):
        return [ProviderResult(unit.id, unit.source, 0.1) for unit in units]
'''


def _write(directory: Path, name: str, source: str) -> Path:
    path = directory / name
    path.write_text(source, encoding="utf-8")
    return path


def test_discover_and_select_engine(tmp_path: Path) -> None:
    _write(tmp_path, "demo_engine.py", ENGINE_SOURCE)
    engines = discover_engine_plugins(tmp_path)
    assert {"demo", "other"} <= {engine.id for engine in engines}

    engine, detected = select_engine(tmp_path, engines)
    assert engine.id == "demo"
    assert detected.confidence == 0.9


def test_select_engine_rejects_low_confidence(tmp_path: Path) -> None:
    _write(tmp_path, "demo_engine.py", ENGINE_SOURCE)
    engines = [engine for engine in discover_engine_plugins(tmp_path) if engine.id == "other"]
    with pytest.raises(EngineNotFoundError, match="motor no reconocido"):
        select_engine(tmp_path, engines)


def test_api_version_mismatch_is_rejected(tmp_path: Path) -> None:
    _write(tmp_path, "bad_engine.py", BAD_API_SOURCE)
    with pytest.raises(PluginApiError, match="api_version"):
        discover_engine_plugins(tmp_path)


def test_discover_provider_classes(tmp_path: Path) -> None:
    _write(tmp_path, "demo_provider.py", PROVIDER_SOURCE)
    classes = discover_provider_classes(tmp_path)
    assert "demo_provider" in [cls.id for cls in classes]

    demo = next(cls for cls in classes if cls.id == "demo_provider")
    instance = demo({})
    assert instance.translate_batch([], "en", "es") == []


def test_broken_local_plugin_is_reported_and_ignored(tmp_path: Path) -> None:
    _write(tmp_path, "broken.py", "raise RuntimeError('roto')\n")
    warnings: list[str] = []
    engines = discover_engine_plugins(tmp_path, warn=warnings.append)
    assert all(engine.id != "broken" for engine in engines)
    assert any("broken.py" in warning for warning in warnings)


def test_discovered_plugin_ids_are_unique() -> None:
    engines = discover_engine_plugins()
    engine_ids = [engine.id for engine in engines]
    assert len(engine_ids) == len(set(engine_ids))

    providers = discover_provider_classes()
    provider_ids = [provider.id for provider in providers]
    assert len(provider_ids) == len(set(provider_ids))
