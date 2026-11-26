"""Inyección de traducciones y publicación casi atómica."""

from __future__ import annotations

import json
import os
import re
import shutil
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from linguaforge.core.errors import InjectionError
from linguaforge.core.models import InjectionReport, TranslationUnit, UnitStatus
from linguaforge.plugins.renpy.tl_parser import (
    _HEADER_RE,
    _line_content,
    _line_starts,
    parse,
    serialize,
)


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def _read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


_FORBIDDEN_DIALOGUE_RE = re.compile(
    r"^\s*(?:translate\s+\S+\s+strings:|old\b)",
    re.MULTILINE,
)


def _strip_strings_blocks(text: str) -> str:
    """Reconstruye el archivo conservando solo bloques de diálogo.

    Usa las mismas cabeceras y límites de bloque que `tl_parser.parse`; así
    cualquier `translate <idioma> strings:` se descarta por completo, no solo
    su primera línea.
    """
    starts = _line_starts(text)
    headers: list[tuple[int, str]] = []
    for index in range(len(starts)):
        match = _HEADER_RE.match(_line_content(text, starts, index))
        if match is not None:
            headers.append((index, match.group(2)))
    if not headers:
        return text
    pieces: list[str] = [text[: starts[headers[0][0]]]]
    for position, (header_index, label) in enumerate(headers):
        start = starts[header_index]
        end = (
            starts[headers[position + 1][0]]
            if position + 1 < len(headers)
            else len(text)
        )
        if label == "strings":
            continue
        pieces.append(text[start:end])
    return "".join(pieces)


def _validate_dialogue_outputs(outputs: dict[Path, str | bytes]) -> None:
    """Ningún archivo de diálogo puede conservar strings:/old."""
    for relative, content in outputs.items():
        if relative.suffix.lower() != ".rpy":
            continue
        if relative.name == "zz_linguaforge_strings.rpy":
            continue
        text = (
            content
            if isinstance(content, str)
            else content.decode("utf-8", "replace")
        )
        if _FORBIDDEN_DIALOGUE_RE.search(text):
            raise InjectionError(
                "validación interna: "
                f"{relative} conserva un bloque strings:/old"
            )


def _quote_old(source: str) -> str:
    """El `source` ya es el contenido crudo del `old` generado por el SDK."""
    return f'"{source}"'


def _quote_target(target: str, unit_id: str) -> str:
    if "\x00" in target:
        raise InjectionError(f"target no serializable para la unidad {unit_id}")
    try:
        target.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise InjectionError(
            f"target no serializable para la unidad {unit_id}"
        ) from exc
    escaped = (
        target.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", "\\r")
        .replace("\n", "\\n")
    )
    return f'"{escaped}"'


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
    dialogue_targets: dict[str, str] = {}
    string_targets: dict[str, tuple[str, float, str]] = {}
    for unit in units:
        status = (
            unit.status
            if isinstance(unit.status, UnitStatus)
            else UnitStatus(unit.status)
        )
        if unit.target is None or status in {UnitStatus.PENDING, UnitStatus.ERROR}:
            continue
        if unit.kind == "string":
            old = unit.source
            current = string_targets.get(old)
            if current is None or unit.confidence > current[1]:
                string_targets[old] = (unit.target, unit.confidence, unit.id)
        else:
            dialogue_targets[unit.id] = unit.target

    outputs: dict[Path, str | bytes] = {}
    for path in sorted(generated.rglob("*")):
        if path.is_dir():
            continue
        relative = path.relative_to(generated)
        if path.suffix.lower() != ".rpy":
            outputs[relative] = path.read_bytes()
            continue

        # Los strings se consolidan aparte: Ren'Py no permite el mismo `old`
        # en dos archivos de traducción. Los bloques strings: del origen se
        # eliminan para no duplicarlos.
        stripped = _strip_strings_blocks(_read_text(path))
        parsed = parse(stripped)
        for entry in parsed.entries:
            if entry.unit_id in dialogue_targets:
                parsed.set_target(
                    entry.unit_id, dialogue_targets[entry.unit_id]
                )
        outputs[relative] = serialize(parsed)

    if string_targets:
        lines = [
            "# Archivo generado por LinguaForge: cadenas de interfaz únicas.",
            f"translate {language} strings:",
            "",
        ]
        for old, (target, _confidence, unit_id) in string_targets.items():
            lines.append(f"    old {_quote_old(old)}")
            lines.append(f"    new {_quote_target(target, unit_id)}")
            lines.append("")
        outputs[Path("zz_linguaforge_strings.rpy")] = (
            "\n".join(lines).rstrip("\n") + "\n"
        )

    if set_default_language:
        outputs[Path("zz_linguaforge_lang.rpy")] = (
            "# Archivo generado por LinguaForge.\n"
            f"define config.default_language = {json.dumps(language)}\n"
        )
    _validate_dialogue_outputs(outputs)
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
