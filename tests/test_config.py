"""Carga y validación de `linguaforge.toml`."""

from __future__ import annotations

from pathlib import Path

import pytest

from linguaforge.core.config import DEFAULT_CHAIN_ORDER, load_config, load_project_config
from linguaforge.core.errors import ConfigError

VALID = """
[project]
name = "mi-juego"
engine = "auto"
source_lang = "en"
target_lang = "es"
game_path = "/ruta/al/juego"

[engine.demo]
sdk_path = "/ruta/sdk"

[chain]
order = ["glossary", "tm", "manual"]
fuzzy_threshold = 0.9
batch_size = 8
max_workers = 2

[providers.argos]
enabled = true

[providers.ollama]
enabled = false
host = "http://127.0.0.1:11434"
model = "qwen"
"""


def test_valid_config(tmp_path: Path) -> None:
    path = tmp_path / "linguaforge.toml"
    path.write_text(VALID, encoding="utf-8")
    config = load_config(path)
    assert config.project.name == "mi-juego"
    assert config.project.engine == "auto"
    assert config.chain.order == ["glossary", "tm", "manual"]
    assert config.chain.fuzzy_threshold == 0.9
    assert config.chain.batch_size == 8
    assert config.chain.max_workers == 2
    assert config.engine_options["demo"]["sdk_path"] == "/ruta/sdk"
    assert config.providers["argos"].enabled is True
    assert config.providers["ollama"].options["model"] == "qwen"


def test_defaults(tmp_path: Path) -> None:
    path = tmp_path / "linguaforge.toml"
    path.write_text(
        '[project]\nname = "demo"\ngame_path = "."\n',
        encoding="utf-8",
    )
    config = load_config(path)
    assert config.project.engine == "auto"
    assert config.project.source_lang == "en"
    assert config.project.target_lang == "es"
    assert config.chain.order == list(DEFAULT_CHAIN_ORDER)
    assert config.chain.fuzzy_threshold == 0.85
    assert config.chain.fuzzy_max_candidates == 2000
    assert config.chain.batch_size == 32
    assert config.chain.max_workers == 1


def test_threshold_error_includes_key_path(tmp_path: Path) -> None:
    path = tmp_path / "linguaforge.toml"
    path.write_text(
        '[project]\nname = "demo"\ngame_path = "."\n'
        "[chain]\nfuzzy_threshold = 1.2\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="chain.fuzzy_threshold"):
        load_config(path)


def test_bool_is_not_a_number(tmp_path: Path) -> None:
    path = tmp_path / "linguaforge.toml"
    path.write_text(
        '[project]\nname = "demo"\ngame_path = "."\n'
        "[chain]\nfuzzy_threshold = true\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="chain.fuzzy_threshold"):
        load_config(path)


def test_batch_size_must_be_positive(tmp_path: Path) -> None:
    path = tmp_path / "linguaforge.toml"
    path.write_text(
        '[project]\nname = "demo"\ngame_path = "."\n'
        "[chain]\nbatch_size = 0\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="chain.batch_size"):
        load_config(path)


@pytest.mark.parametrize("value", ["-1", "1.5", "true"])
def test_fuzzy_max_candidates_validation(tmp_path: Path, value: str) -> None:
    path = tmp_path / "linguaforge.toml"
    path.write_text(
        '[project]\nname = "demo"\ngame_path = "."\n'
        f"[chain]\nfuzzy_max_candidates = {value}\n",
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="chain.fuzzy_max_candidates"):
        load_config(path)


def test_fuzzy_max_candidates_zero_is_valid(tmp_path: Path) -> None:
    path = tmp_path / "linguaforge.toml"
    path.write_text(
        '[project]\nname = "demo"\ngame_path = "."\n'
        "[chain]\nfuzzy_max_candidates = 0\n",
        encoding="utf-8",
    )
    assert load_config(path).chain.fuzzy_max_candidates == 0


def test_engine_section_must_be_table(tmp_path: Path) -> None:
    path = tmp_path / "linguaforge.toml"
    path.write_text(
        '[project]\nname = "demo"\ngame_path = "."\n'
        '[engine]\ndemo = "no es tabla"\n',
        encoding="utf-8",
    )
    with pytest.raises(ConfigError, match="engine.demo"):
        load_config(path)


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="No se pudo leer"):
        load_config(tmp_path / "no-existe.toml")


def test_load_project_config(tmp_path: Path) -> None:
    (tmp_path / "linguaforge.toml").write_text(
        '[project]\nname = "demo"\ngame_path = "."\n',
        encoding="utf-8",
    )
    assert load_project_config(tmp_path).project.name == "demo"
