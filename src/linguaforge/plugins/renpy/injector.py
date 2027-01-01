"""Inyección de traducciones y publicación casi atómica."""

from __future__ import annotations

import ast
import json
import os
import re
import shutil
import struct
import sys
import zlib
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from linguaforge.core.errors import InjectionError
from linguaforge.core.models import InjectionReport, TranslationUnit, UnitStatus
from linguaforge.plugins.renpy import capture as capture_tools
from linguaforge.plugins.renpy import fonts as font_tools
from linguaforge.plugins.renpy.archives import find_archives
from linguaforge.plugins.renpy.rpa_extractor import RpaError, read_entry, read_index
from linguaforge.plugins.renpy.sdk import detect_game_engine_version
from linguaforge.plugins.renpy.tl_parser import (
    _HEADER_RE,
    _line_content,
    _line_starts,
    parse,
    quote_renpy_literal,
    serialize,
)


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def _read_text(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


_LANGUAGE_MARKER = "# Archivo generado por LinguaForge: idioma forzado.\n"
_ALIAS_MARKER = "# Archivo generado por LinguaForge: alias de idioma.\n"


def _language_force_file(language: str, marker: str) -> str:
    literal = json.dumps(language)
    return (
        marker
        + f"define config.default_language = {literal}\n"
        + f"define config.language = {literal}\n"
        + "\n"
        + "init -999 python:\n"
        + "    import os\n"
        + f"    os.environ[\"RENPY_LANGUAGE\"] = {literal}\n"
        + "\n"
        + "init 999 python:\n"
        + "    try:\n"
        + "        _lf_string_types = (basestring,)\n"
        + "    except NameError:\n"
        + "        _lf_string_types = (str,)\n"
        + f"    _lf_language = {literal}\n"
        + "    try:\n"
        + "        config.language = _lf_language\n"
        + "        config.default_language = _lf_language\n"
        + "    except Exception:\n"
        + "        pass\n"
        + "    if not getattr(renpy, \"_lf_language_guard\", False):\n"
        + "        renpy._lf_language_target = _lf_language\n"
        + "        renpy._lf_change_language_original = renpy.change_language\n"
        + "        def _lf_change_language(language, force=False):\n"
        + "            if language is None or (\n"
        + "                isinstance(language, _lf_string_types)\n"
        + "                and language.lower() == \"english\"\n"
        + "            ):\n"
        + "                language = renpy._lf_language_target\n"
        + "            return renpy._lf_change_language_original(\n"
        + "                language, force=force\n"
        + "            )\n"
        + "        renpy.change_language = _lf_change_language\n"
        + "        renpy._lf_language_guard = True\n"
        + "\n"
    )


def _forced_language_file(language: str) -> str:
    """Fuerza el idioma antes de `_init_language` y ante cambios del juego."""
    return _language_force_file(language, _LANGUAGE_MARKER)


def _is_ours(path: Path) -> bool:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            return handle.readline() in {_LANGUAGE_MARKER, _ALIAS_MARKER}
    except OSError:
        return False


_FORBIDDEN_DIALOGUE_RE = re.compile(
    r"^\ufeff?\s*translate\s+\S+\s+strings\s*:\s*$",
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
        content = _line_content(text, starts, index).lstrip("\ufeff")
        match = _HEADER_RE.match(content)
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


def _validate_generated_literals(
    outputs: Mapping[Path, str | bytes],
    expected: Mapping[str, str],
) -> None:
    """Valida old/new como literales de una línea y su ida y vuelta."""
    seen_old: dict[str, tuple[str, int]] = {}
    for relative, content in outputs.items():
        if relative.suffix.lower() != ".rpy":
            continue
        if relative.name != "zz_linguaforge_strings.rpy":
            continue
        text = (
            content
            if isinstance(content, str)
            else content.decode("utf-8", "replace")
        )
        pending: tuple[str, str, int] | None = None
        for lineno, line in enumerate(text.splitlines(), 1):
            match = re.match(r"^\s*(old|new)\s+(.*)$", line)
            if match is None:
                continue
            kind, literal = match.group(1), match.group(2).strip()
            try:
                value = ast.literal_eval(literal)
            except (SyntaxError, ValueError) as exc:
                raise InjectionError(
                    "validación interna: "
                    f"{relative}:{lineno} {kind} no es un literal de una línea"
                ) from exc
            if not isinstance(value, str):
                raise InjectionError(
                    "validación interna: "
                    f"{relative}:{lineno} {kind} no es una cadena"
                )
            if kind == "old":
                if pending is not None:
                    raise InjectionError(
                        "validación interna: "
                        f"{relative}:{lineno} old sin new anterior"
                    )
                if value in seen_old:
                    other_file, other_line = seen_old[value]
                    raise InjectionError(
                        "validación interna: old duplicado en "
                        f"{relative}:{lineno} (ya en {other_file}:{other_line})"
                    )
                seen_old[value] = (str(relative), lineno)
                pending = (value, relative.as_posix(), lineno)
            else:
                if pending is None:
                    raise InjectionError(
                        "validación interna: "
                        f"{relative}:{lineno} new sin old"
                    )
                old_value, old_file, old_line = pending
                if old_value in expected and value != expected[old_value]:
                    raise InjectionError(
                        "validación interna: ida y vuelta distinta en "
                        f"{relative}:{lineno} (old en {old_file}:{old_line})"
                    )
                pending = None
        if pending is not None:
            raise InjectionError(
                "validación interna: "
                f"{relative}:{pending[2]} old sin new"
            )


def _quote_old(source: str) -> str:
    return quote_renpy_literal(source)


def _quote_target(target: str, unit_id: str) -> str:
    return quote_renpy_literal(target, unit_id)


def _base_root(path: Path | str) -> Path:
    """Raíz del juego: acepta la carpeta que contiene game/ o la propia game/."""
    root = Path(path)
    if (
        root.name == "game"
        and root.is_dir()
        and not (root / "game").is_dir()
    ):
        return root.parent
    return root


def _archive_has_language(game_root: Path, language: str) -> bool:
    """Indica si algún .rpa/.rpi del juego ya trae traducciones para `language`."""
    prefix = f"tl/{language.casefold()}/"
    script_dir = (
        game_root / "game"
        if (game_root / "game").is_dir()
        else game_root
    )
    for archive in find_archives(script_dir):
        try:
            index = read_index(archive)
        except (RpaError, OSError):
            return True
        for name in index:
            normalized = name.replace("\\", "/").lstrip("/").casefold()
            while normalized.startswith("./"):
                normalized = normalized[2:]
            if normalized.startswith("assets/game/"):
                normalized = normalized[len("assets/game/") :]
            elif normalized.startswith("game/"):
                normalized = normalized[len("game/") :]
            if normalized.startswith(prefix):
                return True
    return False


def _retarget_language(text: str, source: str, target: str) -> str:
    """Cambia el idioma de las cabeceras `translate <idioma> ...`."""
    if source == target:
        return text
    pattern = re.compile(
        rf"(?m)^(\ufeff?\s*translate\s+){re.escape(source)}(\s+)"
    )

    def replace(match: re.Match[str]) -> str:
        return f"{match.group(1)}{target}{match.group(2)}"

    return pattern.sub(replace, text)


def _unique_backup(base: Path) -> Path:
    candidate = base
    suffix = 1
    while candidate.exists():
        candidate = base.with_name(f"{base.name}-{suffix}")
        suffix += 1
    return candidate


_RPYC_MAGIC = b"RENPY RPC2"
_FONT_SUFFIXES = {".ttf", ".otf", ".ttc"}
_FALLBACK_FONT = "DejaVuSans.ttf"
_LANG_ALIAS_FILE = "zz_linguaforge_language_alias.rpy"


def _language_alias_source(source_language: str, target_language: str) -> str:
    """Código que redirige el selector de idioma del juego al español.

    Muchos juegos solo ofrecen el idioma base y el `source_lang` incluido
    (por ejemplo ruso e inglés). Si publicamos el español en un código
    aislado, el selector nunca lo elige. Este alias hace que el botón del
    idioma fuente cargue el código aislado.
    """
    return (
        "# Archivo generado por LinguaForge: alias de idioma.\n"
        "init 999 python:\n"
        "    import renpy.store as _lf_store\n"
        f"    _lf_alias_source = {json.dumps(source_language)}\n"
        f"    _lf_alias_target = {json.dumps(target_language)}\n"
        "    if not getattr(_lf_store, \"_lf_language_alias\", False):\n"
        "        _lf_original_language = getattr(\n"
        "            _lf_store, \"Language\", None\n"
        "        )\n"
        "        if _lf_original_language is not None:\n"
        "            def _lf_language_alias(\n"
        "                language, *args, **kwargs\n"
        "            ):\n"
        "                if language == _lf_alias_source:\n"
        "                    language = _lf_alias_target\n"
        "                return _lf_original_language(\n"
        "                    language, *args, **kwargs\n"
        "                )\n"
        "            _lf_store.Language = _lf_language_alias\n"
        "        _lf_original_setvariable = getattr(\n"
        "            _lf_store, \"SetVariable\", None\n"
        "        )\n"
        "        if _lf_original_setvariable is not None:\n"
        "            def _lf_setvariable_alias(\n"
        "                name, value, *args, **kwargs\n"
        "            ):\n"
        "                if (\n"
        "                    name == \"config.language\"\n"
        "                    and value == _lf_alias_source\n"
        "                ):\n"
        "                    value = _lf_alias_target\n"
        "                return _lf_original_setvariable(\n"
        "                    name, value, *args, **kwargs\n"
        "                )\n"
        "            _lf_store.SetVariable = _lf_setvariable_alias\n"
        "        _lf_store._lf_language_alias = True\n"
    )

_UI_PATCH_FILE = "zz_linguaforge_ui.rpy"
_UI_PATCH = """# Archivo generado por LinguaForge: traduce texto dinámico de pantallas.
init 999 python:
    import renpy.text.text as _lf_text_module

    try:
        _lf_text_types = (basestring,)
    except NameError:
        _lf_text_types = (str,)

    if not getattr(_lf_text_module.Text, "_lf_ui_patched", False):
        _lf_ui_original = _lf_text_module.Text.__init__

        def _lf_ui_text_init(self, text, *args, **kwargs):
            if isinstance(text, _lf_text_types):
                try:
                    text = renpy.translation.translate_string(text)
                except Exception:
                    pass
            elif isinstance(text, list):
                try:
                    text = [
                        renpy.translation.translate_string(item)
                        if isinstance(item, _lf_text_types)
                        else item
                        for item in text
                    ]
                except Exception:
                    pass
            return _lf_ui_original(self, text, *args, **kwargs)

        _lf_text_module.Text.__init__ = _lf_ui_text_init
        _lf_text_module.Text._lf_ui_patched = True
"""

_FONT_FILE = "zz_linguaforge_fonts.rpy"
_BACKUP_DIR = "linguaforge_backups"
_BACKUP_MARKER = ".linguaforge_backup"
_LEGACY_BACKUP_RE = re.compile(r"^.+\.bak-\d{8}-\d{6}(?:-\d+)?$")


def _rpyc_payloads(data: bytes) -> list[bytes]:
    """Devuelve los bloques descomprimidos de un .rpyc, si es RPC2."""
    if not data.startswith(_RPYC_MAGIC):
        return [data]
    payloads: list[bytes] = []
    position = 10
    while position + 12 <= len(data):
        slot, start, length = struct.unpack("<III", data[position : position + 12])
        position += 12
        if slot == 0:
            break
        if not length or start + length > len(data):
            continue
        try:
            payloads.append(zlib.decompress(data[start : start + length]))
        except zlib.error:
            continue
    return payloads


def _normalized_archive_name(name: str) -> str:
    """Normaliza una ruta interna de RPA para compararla sin prefijos."""
    normalized = name.replace("\\", "/").lstrip("/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    if normalized.lower().startswith("assets/game/"):
        normalized = normalized[len("assets/game/") :]
    elif normalized.lower().startswith("game/"):
        normalized = normalized[len("game/") :]
    return normalized


def _script_blobs(root: Path):
    """Bloques de guion utilizables, sin archivos generados por LinguaForge."""
    root = _base_root(root)
    game = root / "game"
    if not game.is_dir():
        return
    for path in sorted(game.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(game)
        if "tl" in relative.parts[:-1] or path.name.startswith("zz_linguaforge_"):
            continue
        suffix = path.suffix.lower()
        if suffix == ".rpy":
            try:
                yield path.read_bytes()
            except OSError:
                continue
        elif suffix == ".rpyc":
            try:
                data = path.read_bytes()
            except OSError:
                continue
            for payload in _rpyc_payloads(data):
                yield payload
    for archive in sorted(find_archives(game)):
        try:
            index = read_index(archive)
        except (RpaError, OSError):
            continue
        for name, entry in sorted(index.items()):
            normalized = _normalized_archive_name(name)
            lower = normalized.lower()
            if not lower.endswith((".rpy", ".rpyc")):
                continue
            if "tl" in Path(normalized).parts[:-1] or Path(
                normalized
            ).name.startswith("zz_linguaforge_"):
                continue
            try:
                data = read_entry(archive, entry)
            except (RpaError, OSError):
                continue
            if lower.endswith(".rpy"):
                yield data
            else:
                for payload in _rpyc_payloads(data):
                    yield payload


def _font_references(root: Path, names: set[str]) -> tuple[set[str], set[str]]:
    """Fuentes mencionadas en el guion y fuentes usadas en ``{font=...}``."""
    used: set[str] = set()
    inline: set[str] = set()
    needles = {name.encode("utf-8"): name for name in names}
    inline_re = re.compile(rb"\{font=([^}]{1,200})\}", re.IGNORECASE)
    for blob in _script_blobs(root):
        for needle, name in needles.items():
            if needle in blob:
                used.add(name)
        for match in inline_re.finditer(blob):
            value = match.group(1).decode("utf-8", "replace").strip().strip("\"'")
            base = Path(value).name
            if base in names:
                inline.add(base)
    return used, inline


def _collect_fonts(root: Path) -> dict[str, dict[str, Any]]:
    """Metadatos de fuentes sueltas y empaquetadas, sin extraer nada."""
    root = _base_root(root)
    game = root / "game"
    fonts: dict[str, dict[str, Any]] = {}

    def add(name: str, path: str, data: bytes | None) -> None:
        key = Path(name.replace("\\", "/")).name
        if key in fonts:
            return
        missing = None if data is None else font_tools.missing_spanish(data)
        if missing is None:
            return
        fonts[key] = {
            "name": key,
            "path": path,
            "missing": missing,
        }

    if game.is_dir():
        for path in sorted(game.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in _FONT_SUFFIXES:
                continue
            relative = path.relative_to(game)
            if "tl" in relative.parts[:-1] or path.name.startswith(
                "zz_linguaforge_"
            ):
                continue
            try:
                data = path.read_bytes()
            except OSError:
                data = None
            add(path.name, relative.as_posix(), data)
        for archive in sorted(find_archives(game)):
            try:
                index = read_index(archive)
            except (RpaError, OSError):
                continue
            for name, entry in sorted(index.items()):
                normalized = _normalized_archive_name(name)
                if Path(normalized).suffix.lower() not in _FONT_SUFFIXES:
                    continue
                if "tl" in Path(normalized).parts[:-1] or Path(
                    normalized
                ).name.startswith("zz_linguaforge_"):
                    continue
                try:
                    data = read_entry(archive, entry)
                except (RpaError, OSError):
                    data = None
                add(normalized, normalized, data)
    return fonts


def _find_fallback(
    root: Path, options: Mapping[str, Any]
) -> tuple[str | None, Path | None]:
    candidates: list[Path] = []
    sdk = options.get("sdk") or options.get("sdk_path")
    if sdk:
        candidates.append(Path(sdk) / "renpy" / "common" / _FALLBACK_FONT)
    candidates.append(root / "renpy" / "common" / _FALLBACK_FONT)
    candidates.append(root / "game" / "renpy" / "common" / _FALLBACK_FONT)
    if root.name == "game" and root.parent != root:
        candidates.append(root.parent / "renpy" / "common" / _FALLBACK_FONT)
    for candidate in candidates:
        if not candidate.is_file():
            continue
        try:
            data = candidate.read_bytes()
        except OSError:
            continue
        if font_tools.missing_spanish(data) == []:
            return _FALLBACK_FONT, candidate
    return None, None


def font_fallback_outputs(
    root: Path | str,
    options: Mapping[str, Any] | None = None,
) -> tuple[dict[Path, str], dict[str, Any]]:
    """Genera el archivo de FontGroup para fuentes sin glifos españoles.

    Devuelve ``({ruta: contenido}, informe)``. Si no hace falta o no hay un
    respaldo completo, devuelve un diccionario vacío y explica el motivo.
    """
    settings = dict(options or {})
    root = _base_root(root)
    report: dict[str, Any] = {
        "enabled": bool(settings.get("font_fallback", True)),
        "fallback": None,
        "wrapped": [],
        "inline_legacy": [],
        "skipped": [],
        "message": "",
    }
    if not report["enabled"]:
        report["message"] = "respaldo de fuentes desactivado"
        return {}, report
    fallback, fallback_path = _find_fallback(root, settings)
    if fallback is None or fallback_path is None:
        report["message"] = (
            "no se encontró una fuente de respaldo completa "
            "(DejaVuSans.ttf); no se genera FontGroup"
        )
        return {}, report
    report["fallback"] = str(fallback_path)

    fonts = _collect_fonts(root)
    problematic = {
        name: info for name, info in fonts.items() if info["missing"]
    }
    if not problematic:
        report["message"] = "todas las fuentes cubren el español"
        return {}, report
    used, inline = _font_references(root, set(problematic))
    selected = {
        name: info for name, info in problematic.items() if name in used
    }
    if not selected:
        report["message"] = "ninguna fuente problemática está en uso"
        return {}, report

    version = detect_game_engine_version(root)
    legacy = version is not None and tuple(version[:2]) < (8, 3)
    inline_legacy = sorted(set(inline) & set(selected)) if legacy else []
    report["inline_legacy"] = inline_legacy

    lines = [
        "# Archivo generado por LinguaForge: respaldo de glifos por carácter.",
        "# No modifica ni sustituye las fuentes del juego.",
        "# Respaldo: " + fallback,
    ]
    for name in sorted(selected):
        item = selected[name]
        missing = "".join(item["missing"])
        report["wrapped"].append(
            {
                "name": name,
                "path": item["path"],
                "missing": missing,
                "most": len(item["missing"]) >= 10,
            }
        )
        lines.append(
            f"# {name} ({item['path']}): faltan {missing}"
        )
    if inline_legacy:
        lines.append(
            "# Motores < 8.3: las etiquetas {font=...} no usan FontGroup."
        )
    lines.extend(["", "init 1500 python:", "    _lf_font_groups = {}"])

    for index, name in enumerate(sorted(selected)):
        item = selected[name]
        variable = f"_lf_font_{index}"
        lines.append(f"    {variable} = FontGroup()")
        for char in item["missing"]:
            lines.append(
                f'    {variable}.add("{fallback}", {ord(char)}, {ord(char)})'
            )
        lines.append(
            f'    if renpy.version_tuple[0] >= 7:\n'
            f'        {variable}.add("{item["path"]}", None, None)\n'
            f"    else:\n"
            f'        {variable}.add("{item["path"]}", 0, 0x10ffff)'
        )
        lines.append(f'    _lf_font_groups["{item["path"]}"] = {variable}')
        if Path(item["path"]).name != item["path"]:
            lines.append(
                f'    _lf_font_groups["{Path(item["path"]).name}"] = {variable}'
            )

    lines.extend(
        [
            "    _lf_name_map = getattr(renpy.config, \"font_name_map\", None)",
            "    if _lf_name_map is not None:",
            "        for _lf_key, _lf_group in _lf_font_groups.items():",
            "            _lf_name_map[_lf_key] = _lf_group",
            "    def _lf_apply_font_groups():",
            "        _lf_changed = False",
            "        try:",
            "            _lf_styles = list(renpy.style.styles.values())",
            "        except Exception:",
            "            _lf_styles = []",
            "        for _lf_style in _lf_styles:",
            "            try:",
            "                _lf_new = _lf_font_groups.get(_lf_style.font)",
            "            except Exception:",
            "                _lf_new = None",
            "            if _lf_new is not None:",
            "                _lf_style.font = _lf_new",
            "                _lf_changed = True",
            "        try:",
            "            _lf_character = renpy.character.ADVCharacter",
            "        except Exception:",
            "            _lf_character = None",
            "        if _lf_character is not None:",
            "            for _lf_name in dir(renpy.store):",
            "                try:",
            "                    _lf_value = getattr(renpy.store, _lf_name)",
            "                except Exception:",
            "                    continue",
            "                if not isinstance(_lf_value, _lf_character):",
            "                    continue",
            "                for _lf_arg_name in (\"who_args\", \"what_args\"):",
            "                    _lf_args = getattr(_lf_value, _lf_arg_name, None)",
            "                    if _lf_args is None:",
            "                        continue",
            "                    try:",
            "                        _lf_new = _lf_font_groups.get(",
            "                            _lf_args.get(\"font\")",
            "                        )",
            "                    except Exception:",
            "                        _lf_new = None",
            "                    if _lf_new is not None:",
            "                        _lf_args[\"font\"] = _lf_new",
            "                        _lf_changed = True",
            "        if _lf_changed:",
            "            try:",
            "                renpy.style.rebuild()",
            "            except Exception:",
            "                pass",
            "    _lf_apply_font_groups()",
            "    _lf_start_callbacks = getattr(",
            "        renpy.config, \"start_callbacks\", None",
            "    )",
            "    if _lf_start_callbacks is not None:",
            "        _lf_start_callbacks.append(_lf_apply_font_groups)",
            "",
        ]
    )
    return {Path(_FONT_FILE): "\n".join(lines)}, report


def _build_outputs(
    generated: Path,
    units: Sequence[TranslationUnit],
    language: str,
    set_default_language: bool,
    output_language: str | None = None,
) -> dict[Path, str | bytes]:
    target_language = output_language or language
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
            target = capture_tools.fix_tagged_date(old, unit.target)
            current = string_targets.get(old)
            if current is None or unit.confidence > current[1]:
                string_targets[old] = (target, unit.confidence, unit.id)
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

        stripped = _strip_strings_blocks(_read_text(path))
        stripped = _retarget_language(stripped, language, target_language)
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
            f"translate {target_language} strings:",
            "",
        ]
        for old, (target, _confidence, unit_id) in string_targets.items():
            lines.append(f"    old {_quote_old(old)}")
            lines.append(f"    new {_quote_target(target, unit_id)}")
            lines.append("")
        outputs[Path("zz_linguaforge_strings.rpy")] = (
            "\n".join(lines).rstrip("\n") + "\n"
        )
        outputs[Path(_UI_PATCH_FILE)] = _UI_PATCH

    if set_default_language:
        outputs[Path("zz_linguaforge_lang.rpy")] = _language_force_file(
            target_language,
            "# Archivo generado por LinguaForge: idioma forzado.\n",
        )
    _validate_dialogue_outputs(outputs)
    _validate_generated_literals(
        outputs,
        {
            old: target
            for old, (target, _confidence, _unit_id) in string_targets.items()
        },
    )
    return outputs


def _backup_root(game_root: Path) -> Path:
    return game_root / _BACKUP_DIR


def _mark_backup(path: Path, language: str) -> None:
    _write_text(
        path / _BACKUP_MARKER,
        "LinguaForge backup\n"
        f"language={language}\n",
    )


def _relocate_legacy_backups(game_root: Path, language: str) -> list[Path]:
    """Mueve respaldos antiguos fuera de game/tl para que Ren'Py no los lea."""
    tl = game_root / "game" / "tl"
    if not tl.is_dir():
        return []
    root = _backup_root(game_root)
    moved: list[Path] = []
    for path in sorted(tl.iterdir()):
        if not path.is_dir() or not _LEGACY_BACKUP_RE.match(path.name):
            continue
        if not path.name.startswith(f"{language}.bak-"):
            continue
        root.mkdir(parents=True, exist_ok=True)
        destination = _unique_backup(root / f"legacy-{path.name}")
        path.rename(destination)
        moved.append(destination)
    return moved


def _publish(
    game_root: Path,
    language: str,
    output_dir: Path,
    overwrite: bool,
) -> tuple[list[Path], Path | None]:
    game_tl = game_root / "game" / "tl"
    game_tl.mkdir(parents=True, exist_ok=True)
    target = game_tl / language
    temporary = game_tl / f".{language}.tmp-{os.getpid()}"
    backup_root = _backup_root(game_root)
    trash: Path | None = None
    backup: Path | None = None

    if temporary.exists():
        shutil.rmtree(temporary)
    shutil.copytree(output_dir, temporary)

    try:
        if target.exists():
            backup_root.mkdir(parents=True, exist_ok=True)
            if overwrite:
                trash = backup_root / f".{language}.old-{os.getpid()}"
                if trash.exists():
                    shutil.rmtree(trash)
                target.rename(trash)
            else:
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                backup = _unique_backup(backup_root / f"{language}.bak-{stamp}")
                target.rename(backup)
                _mark_backup(backup, language)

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
    root = _base_root(game_root)
    work = Path(workspace)
    language = str(options.get("language_name", "spanish"))
    if not re.fullmatch(r"[A-Za-z0-9_-]+", language):
        raise InjectionError(
            f"nombre de idioma inválido para inyectar: {language!r}"
        )
    moved: list[Path] = []
    if not options.get("dry_run", False):
        moved = _relocate_legacy_backups(root, language)
        for path in moved:
            print(
                "aviso: respaldo antiguo movido fuera de game/tl: " + str(path),
                file=sys.stderr,
            )
    generated = work / "tl_generated" / language
    if not generated.is_dir():
        raise InjectionError("ejecuta extract primero")

    requested_publish = options.get("publish_language")
    if requested_publish:
        publish_language = str(requested_publish)
        if not re.fullmatch(r"[A-Za-z0-9_-]+", publish_language):
            raise InjectionError(
                f"nombre de idioma inválido para publicar: {publish_language!r}"
            )
    else:
        publish_language = language
        if _archive_has_language(root, language):
            publish_language = f"{language}_lf"
    remapped = publish_language != language

    outputs = _build_outputs(
        generated,
        units,
        language,
        bool(options.get("set_default_language", False)) or remapped,
        publish_language,
    )
    font_outputs, font_report = font_fallback_outputs(root, options)
    outputs.update(font_outputs)
    for item in font_report.get("wrapped", []):
        print(
            "aviso: fuente envuelta: "
            f"{item['name']} (faltan {item['missing']}); respaldo "
            f"{font_report.get('fallback')}",
            file=sys.stderr,
        )
        if item.get("most"):
            print(
                "aviso: "
                f"{item['name']} no cubre casi nada del español; "
                "el estilo del texto que la use cambiará",
                file=sys.stderr,
            )
    for name in font_report.get("inline_legacy", []):
        print(
            "aviso: "
            f"{name} aparece en {{font=...}}; en motores < 8.3 no se "
            "puede envolver por carácter",
            file=sys.stderr,
        )
    if font_report.get("message") and not font_report.get("wrapped"):
        print(
            "aviso: respaldo de fuentes: " + str(font_report["message"]),
            file=sys.stderr,
        )

    forced_file = root / "game" / "zz_linguaforge_language.rpy"
    alias_file = root / "game" / _LANG_ALIAS_FILE
    alias_language = options.get("alias_language")
    capture_file = root / "game" / capture_tools.CAPTURE_SCRIPT
    intended = sorted(
        root / "game" / "tl" / publish_language / relative
        for relative in outputs
    )
    if options.get("capture"):
        intended.append(capture_file)

    if options.get("dry_run", False):
        if remapped:
            intended.append(forced_file)
        if alias_language:
            intended.append(alias_file)
        return InjectionReport(written_files=intended)

    output_dir = work / "tl_out" / publish_language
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

    written, backup = _publish(
        root,
        publish_language,
        output_dir,
        bool(options.get("overwrite", False)),
    )

    if remapped:
        _write_text(forced_file, _forced_language_file(publish_language))
        written.append(forced_file)
    elif forced_file.is_file() and _is_ours(forced_file):
        forced_file.unlink()

    if alias_language:
        _write_text(
            alias_file,
            _language_alias_source(str(alias_language), publish_language),
        )
        written.append(alias_file)
    elif alias_file.is_file() and _is_ours(alias_file):
        alias_file.unlink()

    if options.get("capture"):
        _write_text(capture_file, capture_tools.capture_script())
        written.append(capture_file)
        print(
            "aviso: modo de captura activado: " + str(capture_file),
            file=sys.stderr,
        )

    return InjectionReport(
        written_files=sorted(written),
        backup_path=backup,
    )
