"""Extracción de unidades desde archivos de traducción generados por el SDK."""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from linguaforge.core.models import ExtractionResult, TranslationUnit, UnitStatus
from linguaforge.plugins.renpy.archives import (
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

    units: list[TranslationUnit] = []
    warnings: list[str] = [
        FONT_WARNING,
    ]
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
        warnings_for_archives(game_copy, generated)
    )
    warnings.extend(
        partial_extraction_warnings(units, game_copy)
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
