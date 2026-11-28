"""Verificación de la documentación y del ejemplo de plugin."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
CREDITS = ROOT / "CREDITS.md"

DECLARATION = (
    "LinguaForge MVP funciona con juegos Ren'Py que tengan archivos `.rpy` en "
    "claro y con archivos `.rpa` RPA-2/3 que contengan `.rpy`. Los `.rpa` se "
    "desempaquetan e inyectan; los `.rpyc` no se descompilan, por lo que un "
    "juego solo-`.rpyc` queda en extracción parcial."
)


def test_plugin_example_executes(tmp_path: Path) -> None:
    text = README.read_text(encoding="utf-8")
    start = text.index("<!-- plugin-example:start -->")
    end = text.index("<!-- plugin-example:end -->")
    block = text[start:end]
    code_start = block.index("```python") + len("```python")
    code_end = block.index("```", code_start)
    code = block[code_start:code_end]

    namespace: dict[str, object] = {}
    exec(code, namespace)
    engine_class = namespace["ExampleEngine"]
    game = tmp_path / "juego"
    (game / "game").mkdir(parents=True)
    engine = engine_class()
    assert engine.detect(game).confidence == 0.95
    result = engine.extract(game, tmp_path / "workspace", {})
    assert len(result.units) == 1
    assert engine.inject(game, result.units, tmp_path / "workspace", {}) is not None


def test_help_lists_flow_commands() -> None:
    completed = subprocess.run(
        [sys.executable, "-m", "linguaforge.cli", "--help"],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 0
    for command in (
        "detect",
        "init",
        "extract",
        "translate",
        "inject",
        "review",
        "glossary",
        "tm",
        "models",
        "doctor",
        "doctor-game",
    ):
        assert command in completed.stdout


def test_credits_mentions_reference_license_and_commit() -> None:
    credits = CREDITS.read_text(encoding="utf-8")
    assert "MIT" in credits
    assert "6e04748f0f5f961e16f31f180e7ca761140df51b" in credits
    assert "inspiración de diseño, sin código copiado" in credits
    for name in ("Argos", "Stanza", "Ren'Py SDK"):
        assert name in credits


def test_no_personal_paths_or_sentinels() -> None:
    for path in (README, CREDITS):
        text = path.read_text(encoding="utf-8")
        assert "/home/" not in text
        assert "SENTINEL" not in text
        assert "AUDIT_SENTINEL" not in text


def test_readme_declares_rpa_support() -> None:
    text = README.read_text(encoding="utf-8")
    normalized = " ".join(text.split())
    assert " ".join(DECLARATION.split()) in normalized
    assert "Juegos probados" in text
