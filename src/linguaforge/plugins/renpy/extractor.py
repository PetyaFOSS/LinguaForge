"""Extracción de unidades desde archivos de traducción generados por el SDK."""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from linguaforge.core.models import ExtractionResult, TranslationUnit, UnitStatus
from linguaforge.plugins.renpy import rpa_extractor
from linguaforge.plugins.renpy.archives import (
    find_archives,
    partial_extraction_warnings,
    warnings_for_archives,
)
from linguaforge.plugins.renpy.sdk import (
    detect_game_engine_version,
    get_version,
    locate_sdk,
    run,
    version_text,
)
from linguaforge.plugins.renpy.tl_parser import parse
from linguaforge.plugins.renpy.workspace import build_game_copy

FONT_WARNING = (
    "Verifica que la fuente del juego incluya ñ, á, é, í, ó, ú, ¿, ¡"
)

_HEADLESS_ENV = {
    "SDL_VIDEODRIVER": "dummy",
    "SDL_AUDIODRIVER": "dummy",
}


def _copy_generated(source: Path, destination: Path) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    if source.is_dir():
        shutil.copytree(source, destination)
    else:
        destination.mkdir(parents=True, exist_ok=True)


def _count_loose_scripts(game_dir: Path) -> int:
    """Cuenta .rpy/.rpyc fuera de tl/ (los juegos RPA-only dan 0)."""
    if not game_dir.is_dir():
        return 0
    count = 0
    for path in game_dir.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".rpy", ".rpyc"}:
            continue
        if "tl" in path.relative_to(game_dir).parts[:-1]:
            continue
        count += 1
    return count


def _extract_from_rpa(
    sdk: Path,
    work: Path,
    warning_game_dir: Path,
    archives: list[Path],
    language: str,
    timeout: float,
    warnings: list[str],
) -> tuple[Any, Path, Path]:
    """Desempaqueta .rpa, ejecuta el SDK y limpia el temporal."""
    unpacked = work / "game_unpacked"
    if unpacked.exists():
        shutil.rmtree(unpacked)
    game_dir = unpacked / "game"
    game_dir.mkdir(parents=True)
    generated = work / "tl_generated" / language
    try:
        extracted_total = 0
        for archive in archives:
            files = rpa_extractor.extract(
                archive,
                game_dir,
                suffixes=(".rpy", ".rpyc", ".rpym", ".rpymc"),
                warnings=warnings,
            )
            extracted_total += len(files)
            warnings.append(
                f"Se extrajo {archive.name} para la extracción "
                f"({len(files)} archivos .rpy/.rpyc)."
            )
        if extracted_total == 0:
            warnings.append(
                "El .rpa no contenía archivos .rpy/.rpyc; el SDK solo "
                "podrá extraer cadenas del motor."
            )
        # Un tl/ del propio .rpa no debe confundirse con el generado.
        target_tl = game_dir / "tl" / language
        if target_tl.exists():
            shutil.rmtree(target_tl)
        completed = run(
            sdk,
            unpacked,
            ["translate", language, "--empty"],
            timeout=timeout,
            env_extra=_HEADLESS_ENV,
        )
        _copy_generated(game_dir / "tl" / language, generated)
        return completed, generated, warning_game_dir
    finally:
        if unpacked.exists() and unpacked.parent == work:
            shutil.rmtree(unpacked, ignore_errors=True)


def extract(
    game_root: Path | str,
    workspace: Path | str,
    opts: Mapping[str, Any] | None = None,
) -> ExtractionResult:
    """Ejecuta el SDK sobre una copia y devuelve las unidades."""
    options = dict(opts or {})
    root = Path(game_root)
    work = Path(workspace)
    work.mkdir(parents=True, exist_ok=True)

    sdk = locate_sdk(
        cli_path=options.get("sdk"),
        config_path=options.get("config_path"),
    )
    language = str(options.get("language_name", "spanish"))
    timeout = float(options.get("timeout", 900))
    copy_mode = str(options.get("copy_mode", "scripts"))
    link_threshold = int(options.get("link_threshold", 50_000_000))
    include_common = bool(options.get("include_common", True))

    game_dir = root / "game"
    archives = find_archives(game_dir)
    loose_scripts = _count_loose_scripts(game_dir)
    warnings: list[str] = [
        FONT_WARNING,
    ]

    if archives and loose_scripts < 2:
        completed, generated, warning_game_dir = _extract_from_rpa(
            sdk,
            work,
            game_dir,
            archives,
            language,
            timeout,
            warnings,
        )
    else:
        game_copy = build_game_copy(
            root,
            work / "game_copy",
            mode=copy_mode,
            link_threshold=link_threshold,
        )
        copy_root = game_copy.parent

        completed = run(
            sdk,
            copy_root,
            ["translate", language, "--empty"],
            timeout=timeout,
            env_extra=_HEADLESS_ENV,
        )

        generated_source = game_copy / "tl" / language
        generated = work / "tl_generated" / language
        _copy_generated(generated_source, generated)
        warning_game_dir = game_copy

    units: list[TranslationUnit] = []
    seen: set[str] = set()

    if generated.is_dir():
        for path in sorted(generated.rglob("*.rpy")):
            if not include_common and path.name == "common.rpy":
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except OSError as exc:
                warnings.append(f"{path.name}: no se pudo leer: {exc}")
                continue
            parsed = parse(text)
            warnings.extend(
                f"{path.name}: {warning}" for warning in parsed.warnings
            )
            for entry in parsed.entries:
                if entry.unit_id in seen:
                    continue
                seen.add(entry.unit_id)
                units.append(
                    TranslationUnit(
                        id=entry.unit_id,
                        source=entry.source,
                        target=None,
                        status=UnitStatus.PENDING,
                        provider=None,
                        kind=entry.kind,
                        speaker=entry.speaker,
                        context_prev=entry.context_prev,
                        origin=entry.origin,
                    )
                )

    warnings.extend(
        warnings_for_archives(warning_game_dir, generated)
    )
    warnings.extend(
        partial_extraction_warnings(units, warning_game_dir)
    )

    sdk_version = get_version(sdk)
    engine_version = detect_game_engine_version(root)
    if (
        sdk_version is not None
        and engine_version is not None
        and sdk_version < engine_version
    ):
        warnings.append(
            f"SDK {version_text(sdk_version)} < motor del juego "
            f"{version_text(engine_version)}; la extracción puede fallar"
        )

    if completed.stderr:
        # El SDK puede escribir avisos útiles en stderr sin fallar.
        tail = "\n".join(completed.stderr.splitlines()[-3:]).strip()
        if tail:
            warnings.append(f"SDK: {tail[:500]}")

    return ExtractionResult(units=units, warnings=warnings)
