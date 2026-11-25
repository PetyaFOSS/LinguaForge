"""Configuración de pytest: opciones, skips condicionales y fixtures.

Los tests nunca modifican `tests/fixtures/` directamente: `sample_game`
trabaja siempre sobre una copia en `tmp_path`.
"""

from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

TESTS_DIR = Path(__file__).resolve().parent
FIXTURES_DIR = TESTS_DIR / "fixtures"

_SDK_EXECUTABLES = ("renpy.sh", "renpy.exe", "renpy.py", "renpy")


def pytest_addoption(parser: pytest.Parser) -> None:
    """Añade la opción para ejecutar los benchmarks."""
    parser.addoption(
        "--run-benchmark",
        action="store_true",
        default=False,
        help="ejecuta también los tests marcados como benchmark",
    )


def _looks_like_sdk(path: Path) -> bool:
    """Devuelve True si `path` es un directorio que contiene el SDK."""
    return path.is_dir() and any((path / name).is_file() for name in _SDK_EXECUTABLES)


def _sdk_from_toml() -> Path | None:
    """Lee `[engine.renpy].sdk_path` del `linguaforge.toml` del directorio actual."""
    config_file = Path.cwd() / "linguaforge.toml"
    if not config_file.is_file():
        return None
    try:
        import tomllib

        data: dict[str, Any] = tomllib.loads(config_file.read_text(encoding="utf-8"))
        raw = data.get("engine", {}).get("renpy", {}).get("sdk_path", "")
        return Path(raw).expanduser() if raw else None
    except (OSError, ValueError, AttributeError, TypeError):
        return None


def find_sdk_path() -> Path | None:
    """Localiza el SDK sin ejecutarlo (sección 2 de la especificación).

    Orden: `[engine.renpy].sdk_path` del TOML > `RENPY_SDK` > ejecutable en PATH.
    """
    candidates: list[Path] = []
    toml_path = _sdk_from_toml()
    if toml_path is not None:
        candidates.append(toml_path)
    env_path = os.environ.get("RENPY_SDK", "").strip()
    if env_path:
        candidates.append(Path(env_path).expanduser())
    for executable in ("renpy.sh", "renpy.exe", "renpy"):
        found = shutil.which(executable)
        if found:
            candidates.append(Path(found).resolve().parent)

    for candidate in candidates:
        if _looks_like_sdk(candidate):
            return candidate
    return None


def _argos_en_es_installed() -> bool:
    """Comprueba de forma perezosa que Argos y el paquete en->es existen."""
    try:
        from argostranslate import package  # type: ignore[import-not-found]
    except Exception:  # ImportError y fallos de inicialización de la librería
        return False
    try:
        installed = package.get_installed_packages()
        return any(
            getattr(entry, "from_code", None) == "en"
            and getattr(entry, "to_code", None) == "es"
            for entry in installed
        )
    except Exception:
        return False


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Omite tests según marcadores y disponibilidad del entorno."""
    if not config.getoption("--run-benchmark"):
        skip_benchmark = pytest.mark.skip(
            reason="benchmark: requiere --run-benchmark"
        )
        for item in items:
            if "benchmark" in item.keywords:
                item.add_marker(skip_benchmark)

    if find_sdk_path() is None:
        skip_sdk = pytest.mark.skip(
            reason="sdk: no se localizó el SDK de Ren'Py (TOML/RENPY_SDK/PATH)"
        )
        for item in items:
            if "sdk" in item.keywords:
                item.add_marker(skip_sdk)

    if not _argos_en_es_installed():
        skip_argos = pytest.mark.skip(
            reason="argos: argostranslate o el paquete en->es no están instalados"
        )
        for item in items:
            if "argos" in item.keywords:
                item.add_marker(skip_argos)


@pytest.fixture
def sample_game(tmp_path: Path) -> Path:
    """Copia el juego de ejemplo a `tmp_path` y devuelve la copia."""
    source = FIXTURES_DIR / "renpy_sample_game"
    if not source.is_dir():
        raise FileNotFoundError(
            f"Falta el fixture del juego de ejemplo: {source} (se añade en la Fase 3)"
        )
    destination = tmp_path / "renpy_sample_game"
    shutil.copytree(source, destination)
    return destination


@pytest.fixture
def golden_tl_dir() -> Path:
    """Ruta a la salida dorada de `tl/spanish/` generada con el SDK."""
    return FIXTURES_DIR / "golden" / "tl_spanish"


@pytest.fixture
def sdk_path() -> Path:
    """Ruta del SDK localizada; solo para tests marcados como `sdk`."""
    found = find_sdk_path()
    if found is None:
        pytest.skip("sdk: no se localizó el SDK de Ren'Py")
    return found


def hash_tree(path: Path | str) -> dict[str, str]:
    """Devuelve SHA-256 por archivo relativo a `path`."""
    root = Path(path)
    hashes: dict[str, str] = {}
    for candidate in sorted(root.rglob("*")):
        if candidate.is_file():
            digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
            hashes[str(candidate.relative_to(root))] = digest
    return hashes


@pytest.fixture(name="hash_tree")
def hash_tree_fixture():
    """Expone `hash_tree` como fixture/helper para los tests."""
    return hash_tree
