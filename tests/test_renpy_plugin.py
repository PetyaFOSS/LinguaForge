"""Registro del plugin mediante entry point y delegación básica."""

from __future__ import annotations

from pathlib import Path

from linguaforge.core.plugin_loader import discover_engine_plugins, select_engine
from linguaforge.plugins.renpy import RenpyPlugin


def test_entry_point_discovers_and_selects_plugin(sample_game: Path) -> None:
    engines = discover_engine_plugins()
    assert any(engine.id == "renpy" for engine in engines)

    engine, detected = select_engine(sample_game, engines)
    assert engine.id == "renpy"
    assert detected.engine_id == "renpy"
    assert detected.confidence == 0.95


def test_plugin_metadata() -> None:
    plugin = RenpyPlugin()
    assert plugin.id == "renpy"
    assert plugin.api_version == 1
    assert plugin.name == "Ren'Py"
