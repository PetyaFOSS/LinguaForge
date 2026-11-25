"""Inyección de traducciones y publicación casi atómica."""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from linguaforge.core.errors import InjectionError
from linguaforge.core.models import InjectionReport, TranslationUnit, UnitStatus
from linguaforge.plugins.renpy.tl_parser import parse, serialize


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def _read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


def _unique_backup(base: Path) -> Path:
    candidate = base
    suffix = 1
    while candidate.exists():
        candidate = base.with_name(f"{base.name}-{suffix}")
        suffix += 1
    return candidate


def _build_outputs(
    generated: Path,
    units: Sequence[TranslationUnit],
    language: str,
    set_default_language: bool,
) -> dict[Path, str | bytes]:
    targets: dict[str, str] = {}
    for unit in units:
        status = (
            unit.status
            if isinstance(unit.status, UnitStatus)
            else UnitStatus(unit.status)
        )
        if unit.target is None or status in {UnitStatus.PENDING, UnitStatus.ERROR}:
            continue
        targets[unit.id] = unit.target

    outputs: dict[Path, str | bytes] = {}
    for path in sorted(generated.rglob("*")):
        if path.is_dir():
            continue
        relative = path.relative_to(generated)
        if path.suffix.lower() != ".rpy":
            outputs[relative] = path.read_bytes()
            continue

        parsed = parse(_read_text(path))
        for entry in parsed.entries:
            if entry.unit_id in targets:
                parsed.set_target(entry.unit_id, targets[entry.unit_id])
        outputs[relative] = serialize(parsed)

    if set_default_language:
        outputs[Path("zz_linguaforge_lang.rpy")] = (
            "# Archivo generado por LinguaForge.\n"
            f"define config.default_language = {json.dumps(language)}\n"
        )
    return outputs


def _publish(
    game_root: Path,
    language: str,
    output_dir: Path,
    overwrite: bool,
) -> tuple[list[Path], Path | None]:
    # En juegos empaquetados en .rpa, Ren'Py busca primero los archivos
    # físicos: game/tl/<idioma>/ tiene prioridad sobre el contenido del .rpa.
    # El .rpa original no se modifica nunca.
    game_tl = game_root / "game" / "tl"
    game_tl.mkdir(parents=True, exist_ok=True)
    target = game_tl / language
    temporary = game_tl / f".{language}.tmp-{os.getpid()}"
    trash: Path | None = None
    backup: Path | None = None

    if temporary.exists():
        shutil.rmtree(temporary)
    shutil.copytree(output_dir, temporary)

    try:
        if target.exists():
            if overwrite:
                trash = game_tl / f".{language}.old-{os.getpid()}"
                if trash.exists():
                    shutil.rmtree(trash)
                target.rename(trash)
            else:
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                backup = _unique_backup(game_tl / f"{language}.bak-{stamp}")
                target.rename(backup)

        temporary.rename(target)
    except Exception as exc:
        shutil.rmtree(temporary, ignore_errors=True)
        if trash is not None and trash.exists() and not target.exists():
            trash.rename(target)
        if backup is not None and backup.exists() and not target.exists():
            backup.rename(target)
        raise InjectionError(
            f"No se pudo publicar tl/{language}: {exc}"
        ) from exc
    else:
        if trash is not None and trash.exists():
            shutil.rmtree(trash, ignore_errors=True)

    written = sorted(
        target / relative
        for relative in (
            path.relative_to(output_dir)
            for path in output_dir.rglob("*")
            if path.is_file()
        )
    )
    return written, backup


def inject(
    game_root: Path | str,
    units: Sequence[TranslationUnit],
    workspace: Path | str,
    opts: Mapping[str, Any] | None = None,
) -> InjectionReport:
    """Publica las traducciones en el juego, con respaldo si hace falta."""
    options = dict(opts or {})
    root = Path(game_root)
    work = Path(workspace)
    language = str(options.get("language_name", "spanish"))
    generated = work / "tl_generated" / language
    if not generated.is_dir():
        raise InjectionError("ejecuta extract primero")

    outputs = _build_outputs(
        generated,
        units,
        language,
        bool(options.get("set_default_language", False)),
    )

    output_dir = work / "tl_out" / language
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    for relative, content in outputs.items():
        destination = output_dir / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            destination.write_bytes(content)
        else:
            _write_text(destination, content)

    intended = sorted(
        root / "game" / "tl" / language / relative
        for relative in outputs
    )

    if options.get("dry_run", False):
        return InjectionReport(written_files=intended)

    written, backup = _publish(
        root,
        language,
        output_dir,
        bool(options.get("overwrite", False)),
    )
    return InjectionReport(written_files=written, backup_path=backup)
