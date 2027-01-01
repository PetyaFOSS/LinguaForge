"""Extracción de unidades desde archivos de traducción generados por el SDK."""

from __future__ import annotations

import ast
import json
import re
import shutil
from collections.abc import Mapping
from pathlib import Path, PurePosixPath
from typing import Any

from linguaforge.core.models import ExtractionResult, TranslationUnit, UnitStatus
from linguaforge.plugins.renpy import rpa_extractor, tl_parser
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
from linguaforge.plugins.renpy.tl_parser import _unit_id_strings, parse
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



_DUMP_SCRIPT = r"""
init 999 python:
    import ast
    import io
    import json
    import os
    import re
    import renpy.ast

    try:
        _lf_string_types = (basestring,)
    except NameError:
        _lf_string_types = (str,)

    _lf_call_re = re.compile(
        r"(?<![A-Za-z0-9_])(?:_|__|___|_p)"
        r"(?:\s*\(\s*)(?:u?)([\"'])((?:\\.|(?!\1).)*)\1",
        re.S,
    )
    _lf_triple_re = re.compile(
        r"(?<![A-Za-z0-9_])(?:_|__|___|_p)"
        r"(?:\s*\(\s*)(?:u?)(\"\"\"|\'\'\')(.*?)\1",
        re.S,
    )
    _lf_data_re = re.compile(
        r"(?:renpy\s*\.\s*(?:file|open_file)|open)"
        r"\s*\(\s*([\"'])([^\"']+)\1"
    )
    _lf_ui_re = re.compile(
        r"(?:(?:ui|renpy)\s*\.\s*"
        r"(?:text|textbutton|label|button|notify|say|input)|Text)"
        r"\s*\(\s*([\"'])((?:\\.|(?!\1).)*)\1",
        re.S,
    )

    def _lf_literals(_lf_text):
        _lf_found = []
        if not _lf_text:
            return _lf_found
        for _lf_regex in (_lf_triple_re, _lf_call_re):
            for _lf_match in _lf_regex.finditer(_lf_text):
                _lf_quote = _lf_match.group(1)
                _lf_raw = _lf_quote + _lf_match.group(2) + _lf_quote
                try:
                    _lf_value = ast.literal_eval(_lf_raw)
                except Exception:
                    continue
                if (
                    isinstance(_lf_value, _lf_string_types)
                    and _lf_value
                    and _lf_value not in _lf_found
                ):
                    _lf_found.append(_lf_value)
        return _lf_found

    _lf_plain_re = re.compile(r"([\"'])((?:\\.|(?!\1).)*)\1", re.S)
    _lf_asset_suffixes = (
        ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ogg", ".mp3",
        ".wav", ".opus", ".ttf", ".otf", ".rpy", ".rpyc",
    )
    _lf_text_names = (
        "Text", "text", "_textbutton", "textbutton", "_label", "label",
    )

    def _lf_plain_literals(_lf_text):
        _lf_found = []
        if not _lf_text:
            return _lf_found
        for _lf_match in _lf_plain_re.finditer(_lf_text):
            _lf_quote = _lf_match.group(1)
            _lf_raw = _lf_quote + _lf_match.group(2) + _lf_quote
            try:
                _lf_value = ast.literal_eval(_lf_raw)
            except Exception:
                continue
            if not isinstance(_lf_value, _lf_string_types) or not _lf_value:
                continue
            _lf_flat = re.sub(
                r"\[[^\[\]]*\]|\{[^{}]*\}", "", _lf_value
            )
            if len(re.findall(r"[^\W\d_]", _lf_flat, re.UNICODE)) < 2:
                continue
            if _lf_value.startswith(("#", "gui.", "style.")):
                continue
            if _lf_value.lower().endswith(_lf_asset_suffixes):
                continue
            if _lf_value not in _lf_found:
                _lf_found.append(_lf_value)
        return _lf_found

    def _lf_ui_literals(_lf_text):
        _lf_found = []
        if not _lf_text:
            return _lf_found
        for _lf_match in _lf_ui_re.finditer(_lf_text):
            _lf_quote = _lf_match.group(1)
            _lf_raw = _lf_quote + _lf_match.group(2) + _lf_quote
            try:
                _lf_value = ast.literal_eval(_lf_raw)
            except Exception:
                continue
            if not isinstance(_lf_value, _lf_string_types) or not _lf_value:
                continue
            if len(_lf_value) > 300:
                continue
            _lf_flat = re.sub(
                r"\[[^\[\]]*\]|\{[^{}]*\}", "", _lf_value
            )
            if len(re.findall(r"[^\W\d_]", _lf_flat, re.UNICODE)) < 2:
                continue
            if _lf_value.startswith(("#", "gui.", "style.")):
                continue
            if _lf_value.lower().endswith(_lf_asset_suffixes):
                continue
            if _lf_value not in _lf_found:
                _lf_found.append(_lf_value)
        return _lf_found

    def _lf_is_text_node(_lf_node):
        _lf_disp = getattr(_lf_node, "displayable", None)
        if _lf_disp is None:
            return False
        return getattr(_lf_disp, "__name__", "") in _lf_text_names

    def _lf_screen_strings(_lf_node, _lf_out):
        _lf_positional = getattr(_lf_node, "positional", None) or []
        if _lf_is_text_node(_lf_node) and _lf_positional:
            _lf_first = _lf_positional[0]
            if isinstance(_lf_first, _lf_string_types):
                for _lf_text in _lf_plain_literals(_lf_first):
                    if _lf_text not in _lf_out:
                        _lf_out.append(_lf_text)
        for _lf_expr in _lf_positional:
            if isinstance(_lf_expr, _lf_string_types):
                for _lf_text in _lf_literals(_lf_expr):
                    if _lf_text not in _lf_out:
                        _lf_out.append(_lf_text)
        for _lf_key, _lf_expr in (getattr(_lf_node, "keyword", None) or []):
            if isinstance(_lf_expr, _lf_string_types):
                for _lf_text in _lf_literals(_lf_expr):
                    if _lf_text not in _lf_out:
                        _lf_out.append(_lf_text)
        for _lf_child in (getattr(_lf_node, "children", None) or []):
            _lf_screen_strings(_lf_child, _lf_out)
        for _lf_entry in (getattr(_lf_node, "entries", None) or []):
            try:
                _lf_block = _lf_entry[1]
            except Exception:
                continue
            if _lf_block is not None:
                _lf_screen_strings(_lf_block, _lf_out)

    _lf_units = []
    _lf_translate_items = []
    _lf_translation_say_items = []
    _lf_translation_string_items = []
    _lf_menu_items = []
    _lf_string_items = []
    _lf_data_files = []
    _lf_menus = 0
    try:
        _lf_source_langs = set(
            str(_lf_item).lower()
            for _lf_item in json.loads(
                os.environ.get("LF_DUMP_SOURCE_LANGS", "[]")
            )
        )
    except Exception:
        _lf_source_langs = set()
    _lf_translate_say_type = getattr(renpy.ast, "TranslateSay", None)
    _lf_translate_string_type = getattr(renpy.ast, "TranslateString", None)
    for _lf_node in renpy.game.script.all_stmts:
        _lf_fn = str(getattr(_lf_node, "filename", "") or "")
        _lf_norm = _lf_fn.replace("\\", "/")
        _lf_lang_value = getattr(_lf_node, "language", None)
        _lf_lang = (
            str(_lf_lang_value).lower()
            if isinstance(_lf_lang_value, _lf_string_types)
            else None
        )
        _lf_in_tl = "/tl/" in _lf_norm or _lf_norm.startswith("tl/")
        if (
            _lf_in_tl
            and _lf_lang is not None
            and _lf_lang in _lf_source_langs
        ):
            _lf_origin = _lf_norm
            try:
                _lf_origin = os.path.relpath(_lf_fn, os.getcwd())
            except Exception:
                pass
            _lf_origin = _lf_origin.replace("\\", "/")
            if (
                _lf_translate_string_type is not None
                and isinstance(_lf_node, _lf_translate_string_type)
            ):
                _lf_old = getattr(_lf_node, "old", None)
                _lf_new = getattr(_lf_node, "new", None)
                if _lf_old and _lf_new:
                    _lf_translation_string_items.append({
                        "language": _lf_lang,
                        "old": _lf_old,
                        "new": _lf_new,
                        "origin": _lf_origin,
                    })
            elif (
                _lf_translate_say_type is not None
                and isinstance(_lf_node, _lf_translate_say_type)
            ):
                _lf_id = getattr(_lf_node, "identifier", None)
                _lf_what = getattr(_lf_node, "what", None)
                if _lf_id and _lf_what:
                    _lf_translation_say_items.append({
                        "language": _lf_lang,
                        "id": str(_lf_id),
                        "source": _lf_what,
                        "origin": _lf_origin,
                    })
            elif isinstance(_lf_node, renpy.ast.Translate):
                _lf_block = getattr(_lf_node, "block", []) or []
                _lf_first = _lf_block[0] if _lf_block else None
                _lf_id = getattr(_lf_node, "identifier", None)
                _lf_what = getattr(_lf_first, "what", None) if _lf_first else None
                if _lf_id and _lf_what:
                    _lf_translation_say_items.append({
                        "language": _lf_lang,
                        "id": str(_lf_id),
                        "source": _lf_what,
                        "origin": _lf_origin,
                    })
        if _lf_in_tl:
            continue
        _lf_origin = _lf_norm
        try:
            _lf_origin = os.path.relpath(_lf_fn, os.getcwd())
        except Exception:
            pass
        _lf_common = _lf_norm.startswith("renpy/common/")
        if (
            _lf_norm.startswith("renpy/") or _lf_norm.startswith("lib/")
        ) and not _lf_common:
            continue
        if (
            not _lf_common
            and not _lf_norm.startswith("game/")
            and "/game/" not in _lf_norm
        ):
            _lf_origin = "game/" + _lf_norm
        _lf_line = int(getattr(_lf_node, "linenumber", 0) or 0)
        _lf_code = getattr(_lf_node, "code", None)
        _lf_source = getattr(_lf_code, "source", None)
        if _lf_source:
            for _lf_text in _lf_literals(_lf_source):
                _lf_string_items.append({
                    "source": _lf_text,
                    "origin": _lf_origin.replace("\\", "/"),
                    "line": _lf_line,
                    "from": "code",
                })
            for _lf_text in _lf_ui_literals(_lf_source):
                _lf_string_items.append({
                    "source": _lf_text,
                    "origin": _lf_origin.replace("\\", "/"),
                    "line": _lf_line,
                    "from": "ui",
                })
            for _lf_match in _lf_data_re.finditer(_lf_source):
                _lf_name = _lf_match.group(2)
                if _lf_name.lower().endswith((".txt", ".csv")):
                    if _lf_name not in _lf_data_files:
                        _lf_data_files.append(_lf_name)
        if isinstance(_lf_node, renpy.ast.Screen):
            _lf_screen_found = []
            _lf_screen_strings(_lf_node.screen, _lf_screen_found)
            for _lf_text in _lf_screen_found:
                _lf_string_items.append({
                    "source": _lf_text,
                    "origin": _lf_origin.replace("\\", "/"),
                    "line": _lf_line,
                    "from": "screen",
                })
        if _lf_common:
            continue
        if isinstance(_lf_node, renpy.ast.Translate):
            _lf_block = getattr(_lf_node, "block", [])
            _lf_first = _lf_block[0] if _lf_block else None
            _lf_id = getattr(_lf_node, "identifier", None)
            if (
                getattr(_lf_node, "language", None) is None
                and _lf_id
                and isinstance(_lf_first, renpy.ast.Say)
                and getattr(_lf_first, "what", None)
            ):
                _lf_translate_items.append({
                    "id": str(_lf_id),
                    "source": _lf_first.what,
                    "who": None if getattr(_lf_first, "who", None) is None else _lf_first.who,
                    "origin": _lf_origin,
                    "line": int(getattr(_lf_first, "linenumber", 0) or 0),
                })
            continue
        if isinstance(_lf_node, renpy.ast.Menu):
            _lf_menus += 1
            for _lf_caption, _lf_condition, _lf_block in _lf_node.items:
                if isinstance(_lf_caption, _lf_string_types) and _lf_caption:
                    _lf_menu_items.append({
                        "source": _lf_caption,
                        "origin": _lf_origin if '_lf_origin' in locals() else _lf_norm,
                        "line": _lf_line,
                    })
            continue
        if not isinstance(_lf_node, renpy.ast.Say):
            continue
        _lf_id = getattr(_lf_node, "identifier", None)
        _lf_what = getattr(_lf_node, "what", None)
        if not _lf_id or not _lf_what:
            continue
        _lf_units.append({
            "id": str(_lf_id),
            "source": _lf_what,
            "who": None if getattr(_lf_node, "who", None) is None else _lf_node.who,
            "origin": _lf_origin.replace("\\", "/"),
            "line": _lf_line,
        })
    _lf_config_name = getattr(renpy.config, "name", None)
    if _lf_config_name and _lf_config_name != "A Ren'Py Game":
        _lf_string_items.append({
            "source": _lf_config_name,
            "origin": "game/options.rpy",
            "line": 0,
            "from": "config",
        })
    _lf_payload = json.dumps({
        "say": _lf_units,
        "translates": _lf_translate_items,
        "translations": _lf_translation_say_items,
        "translate_strings": _lf_translation_string_items,
        "menus": _lf_menus,
        "menu_items": _lf_menu_items,
        "strings": _lf_string_items,
        "data_files": _lf_data_files,
    }, ensure_ascii=False)
    if not isinstance(_lf_payload, bytes):
        _lf_payload = _lf_payload.encode("utf-8")
    with io.open(os.environ["LF_DUMP_PATH"], "wb") as _lf_out:
        _lf_out.write(_lf_payload)
"""


def _loose_rpyc_primary(game_dir: Path, archives: list[Path]) -> bool:
    """Detecta el caso solo_rpyc/rpa_solo_rpyc sin depender del informe."""
    rpy = rpyc = 0
    if game_dir.is_dir():
        for path in game_dir.rglob("*"):
            if not path.is_file():
                continue
            if "tl" in path.relative_to(game_dir).parts[:-1]:
                continue
            if path.suffix.lower() in {".rpy", ".rpym"}:
                rpy += 1
            elif path.suffix.lower() in {".rpyc", ".rpymc"}:
                rpyc += 1
    packed_rpy = packed_rpyc = 0
    for archive in archives:
        try:
            index = rpa_extractor.read_index(archive)
        except (rpa_extractor.RpaError, OSError):
            continue
        for name in index:
            normalized = name.replace("\\", "/").lower()
            while normalized.startswith("./"):
                normalized = normalized[2:]
            normalized = normalized.lstrip("/")
            if normalized.startswith("assets/game/"):
                normalized = normalized[len("assets/game/") :]
            elif normalized.startswith("game/"):
                normalized = normalized[len("game/") :]
            parts = normalized.split("/")
            if "tl" in parts[:-1]:
                continue
            if normalized.endswith((".rpy", ".rpym")):
                packed_rpy += 1
            elif normalized.endswith((".rpyc", ".rpymc")):
                packed_rpyc += 1
    if packed_rpy:
        return False
    if rpyc and rpy < 2:
        return True
    if packed_rpyc:
        return True
    return False




_CSV_FIELD_LIMIT = 64
_TEXT_LINE_LIMIT = 200
_DATA_BYTES_LIMIT = 2 * 1024 * 1024
_DATA_UNITS_LIMIT = 10_000


def _safe_data_name(name: str) -> PurePosixPath | None:
    """Normaliza el nombre de un dato leído por el juego sin aceptar escapes."""
    normalized = name.replace("\\", "/").strip().lstrip("/")
    if not normalized:
        return None
    path = PurePosixPath(normalized)
    if path.is_absolute() or any(part == ".." for part in path.parts):
        return None
    return path


def data_string_candidates(text: str) -> list[str]:
    """Extrae candidatos visibles de un archivo de datos referenciado.

    Para CSV se usa el primer campo (listas de palabras tipo
    ``palabra,puntos,...``). Para texto plano se usa la línea completa. Se
    descartan comentarios, claves y valores demasiado largos.
    """
    found: list[str] = []
    seen: set[str] = set()
    for raw in text.splitlines():
        line = raw.strip().lstrip("\ufeff")
        if not line or line.startswith(("#", "//", ";")):
            continue
        if "," in line:
            value = line.split(",", 1)[0].strip()
            if len(value) > _CSV_FIELD_LIMIT:
                continue
        else:
            value = line
            if len(value) > _TEXT_LINE_LIMIT:
                continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1].strip()
        if not value or value[0] in "{[<" or "=" in value:
            continue
        if not re.search(r"[^\W\d_]", value, re.UNICODE):
            continue
        if value in seen:
            continue
        seen.add(value)
        found.append(value)
        if len(found) >= _DATA_UNITS_LIMIT:
            break
    return found


def _strip_renpy_comment(line: str) -> str:
    """Quita un comentario ``#`` fuera de cadenas simples o triples."""
    quote: str | None = None
    triple = False
    index = 0
    while index < len(line):
        char = line[index]
        if quote is not None:
            if char == "\\":
                index += 2
                continue
            if triple and line.startswith(quote * 3, index):
                index += 3
                quote = None
                triple = False
                continue
            if not triple and char == quote:
                quote = None
            index += 1
            continue
        if char in {"'", '"'}:
            quote = char
            triple = line.startswith(char * 3, index)
            index += 3 if triple else 1
            continue
        if char == "#":
            return line[:index]
        index += 1
    return line


def _renpy_literal_at(line: str, start: int) -> tuple[str, int] | None:
    """Lee un literal de texto en ``line[start:]`` y devuelve (valor, fin)."""
    if start >= len(line) or line[start] not in {"'", '"'}:
        return None
    quote = line[start]
    triple = line.startswith(quote * 3, start)
    delimiter = quote * 3 if triple else quote
    index = start + len(delimiter)
    while index < len(line):
        if line[index] == "\\":
            index += 2
            continue
        if line.startswith(delimiter, index):
            raw = line[start : index + len(delimiter)]
            try:
                value = ast.literal_eval(raw)
            except (SyntaxError, ValueError):
                return None
            if not isinstance(value, str):
                return None
            return value, index + len(delimiter)
        if not triple and line[index] == "\n":
            return None
        index += 1
    return None


def _screen_literal_from_statement(line: str) -> str | None:
    """Extrae un literal puro de pantalla; ignora ``_()`` (lo cubre el SDK)."""
    match = re.match(
        r"^\s*(text|textbutton|label|tooltip|alt)(?:\s+|$)",
        line,
    )
    if match is None:
        return None
    rest = line[match.end() :]
    stripped = rest.lstrip()
    offset = match.end() + (len(rest) - len(stripped))
    parsed = _renpy_literal_at(line, offset)
    if parsed is None:
        return None
    value, end = parsed
    tail = line[end:].lstrip()
    if tail.startswith(("+", "%", ".")):
        return None
    if not value.strip() or len(value) > 2000:
        return None
    flat = re.sub(r"\[[^\[\]]*\]|\{[^{}]*\}", "", value)
    if len(re.findall(r"[^\W\d_]", flat, re.UNICODE)) < 2:
        return None
    if value.startswith(("#", "gui.", "style.")):
        return None
    asset_suffixes = (
        ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ogg", ".mp3",
        ".wav", ".opus", ".ttf", ".otf", ".rpy", ".rpyc",
    )
    if value.lower().endswith(asset_suffixes):
        return None
    return value


def screen_literals_from_rpy_text(text: str) -> list[tuple[str, int]]:
    """Devuelve ``(texto, línea)`` de literales visibles de pantallas SL2."""
    results: list[tuple[str, int]] = []
    seen: set[str] = set()
    screen_indent: int | None = None
    skip_indent: int | None = None
    for number, raw in enumerate(text.splitlines(), start=1):
        if number == 1:
            raw = raw.lstrip("\ufeff")
        stripped = raw.lstrip()
        if not stripped:
            continue
        indent = len(raw) - len(stripped)
        if stripped.startswith("#"):
            continue
        without_comment = _strip_renpy_comment(stripped).rstrip()
        if screen_indent is not None and indent <= screen_indent:
            screen_indent = None
            skip_indent = None
        if without_comment.startswith("screen "):
            match = re.match(r"^screen\s+[A-Za-z_]\w*\b.*:\s*$", without_comment)
            if match is not None:
                screen_indent = indent
                skip_indent = None
                continue
        if screen_indent is None:
            continue
        if skip_indent is not None:
            if indent > skip_indent:
                continue
            skip_indent = None
        if re.match(r"^python(?:\s+early)?\s*:\s*$", without_comment):
            skip_indent = indent
            continue
        if stripped.startswith("$"):
            continue
        value = _screen_literal_from_statement(stripped)
        if value is not None and value not in seen:
            seen.add(value)
            results.append((value, number))
    return results


def extract_screen_literals_from_rpy(
    game_dir: Path | str,
) -> list[tuple[str, str, int]]:
    """Recorre ``.rpy``/``.rpym`` de un juego y devuelve literales de pantalla.

    Devuelve ``(texto, origen_relativo, línea)`` con origen ``game/...``.
    """
    root = Path(game_dir)
    if not root.is_dir():
        return []
    found: list[tuple[str, str, int]] = []
    seen: set[str] = set()
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".rpy", ".rpym"}:
            continue
        try:
            relative = path.relative_to(root)
        except ValueError:
            continue
        if "tl" in relative.parts[:-1] or path.name.startswith("zz_linguaforge_"):
            continue
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError:
            continue
        origin = "game/" + relative.as_posix()
        for value, line in screen_literals_from_rpy_text(text):
            if value in seen:
                continue
            seen.add(value)
            found.append((value, origin, line))
    return found


def _script_game_dir(root: Path) -> Path:
    """Carpeta de scripts del juego, aceptando la raíz o la carpeta game/."""
    if (root / "game").is_dir():
        return root / "game"
    if root.name == "game" and root.is_dir():
        return root
    return root / "game"


_ARCHIVE_SCRIPT_SUFFIXES = (
    ".rpy",
    ".rpyc",
    ".rpym",
    ".rpymc",
    ".py",
    ".pyc",
    ".pyo",
)

_ARCHIVE_DATA_SUFFIXES = (
    ".txt",
    ".json",
    ".csv",
    ".tsv",
    ".ini",
    ".dat",
    ".xml",
    ".yaml",
    ".yml",
    ".cfg",
    ".conf",
    ".po",
    ".poem",
    ".strings",
    ".lang",
    ".properties",
)

_ARCHIVE_OVERLAY_SUFFIXES = (
    *_ARCHIVE_SCRIPT_SUFFIXES,
    *_ARCHIVE_DATA_SUFFIXES,
)


def _paired_index_for_data(path: Path) -> Path | None:
    """Para un `.rpa` que en realidad es datos de un `.rpi`, su índice."""
    if path.suffix.lower() != ".rpa":
        return None
    for suffix in (".rpi", ".RPI", ".Rpi"):
        candidate = path.with_suffix(suffix)
        if candidate.is_file():
            return candidate
    try:
        stem = path.stem.casefold()
        for candidate in path.parent.iterdir():
            if (
                candidate.is_file()
                and candidate.suffix.lower() == ".rpi"
                and candidate.stem.casefold() == stem
            ):
                return candidate
    except OSError:
        pass
    return None


def _overlay_archive_files(
    archives: list[Path],
    game_copy: Path,
    warnings: list[str],
    *,
    announce: bool = True,
) -> int:
    """Copia scripts/datos legibles de los RPA a la copia de trabajo.

    Ren'Py prefiere los archivos físicos a los empaquetados; además, así los
    RPA de autor con cabeceras no estándar (que el SDK no sabe abrir) siguen
    aportando sus scripts. Los archivos sueltos originales nunca se pisan.
    """
    total = 0
    for archive in sorted(
        archives, key=lambda item: item.as_posix().casefold(), reverse=True
    ):
        try:
            index = rpa_extractor.read_index(archive)
        except (rpa_extractor.RpaError, OSError) as exc:
            paired_index = _paired_index_for_data(archive)
            if paired_index is None:
                warnings.append(f"No se pudo leer {archive.name}: {exc}")
            continue
        entries: list[tuple[str, Any]] = []
        for name, entry in index.items():
            normalized = name.replace("\\", "/")
            while normalized.startswith("./"):
                normalized = normalized[2:]
            normalized = normalized.lstrip("/")
            entries.append((normalized, entry))
        script_paths = [
            normalized.lower()
            for normalized, _entry in entries
            if normalized.lower().endswith(_ARCHIVE_SCRIPT_SUFFIXES)
        ]
        prefix = ""
        prefix_paths = script_paths or [
            normalized.lower() for normalized, _entry in entries
        ]
        for candidate_prefix in ("assets/game/", "game/"):
            if prefix_paths and all(
                path.startswith(candidate_prefix) for path in prefix_paths
            ):
                prefix = candidate_prefix
                break
        extracted = 0
        for normalized, entry in entries:
            if prefix and normalized.lower().startswith(prefix):
                normalized = normalized[len(prefix) :]
            parts = normalized.split("/")
            if parts and parts[0].lower() in {"tl", "cache", "saves"}:
                continue
            lower = normalized.lower()
            if not lower.endswith(_ARCHIVE_OVERLAY_SUFFIXES):
                continue
            relative = rpa_extractor.safe_relative_name(normalized)
            if relative is None:
                warnings.append(
                    f"{archive.name}: ruta no segura ignorada: {name}"
                )
                continue
            destination = game_copy / relative
            if destination.exists():
                continue
            try:
                data = rpa_extractor.read_entry(archive, entry)
            except (rpa_extractor.RpaError, OSError) as exc:
                warnings.append(
                    f"{archive.name}: no se pudo leer {name}: {exc}"
                )
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            extracted += 1
        if extracted:
            if announce:
                warnings.append(
                    f"Se extrajo {archive.name} para la extracción "
                    f"({extracted} archivos .rpy/.rpyc)."
                )
            total += extracted
    return total


def _data_units(
    root: Path,
    names: list[str],
    warnings: list[str],
) -> list[TranslationUnit]:
    """Añade cadenas de datos que el propio juego lee en tiempo de ejecución.

    Solo se leen archivos referenciados por `renpy.file`, `renpy.open_file`
    u `open` en el código del juego. Así las listas de palabras de minijuegos
    (por ejemplo `poemwords.txt`) se traducen sin necesidad de jugar.
    """
    if not names:
        return []
    game_dir = _script_game_dir(root)
    archives = find_archives(game_dir)
    indexed: list[tuple[Path, dict[str, Any]]] = []
    for archive in archives:
        try:
            indexed.append((archive, rpa_extractor.read_index(archive)))
        except (rpa_extractor.RpaError, OSError):
            continue
    units: list[TranslationUnit] = []
    seen: set[str] = set()
    used_files = 0
    for name in names:
        safe = _safe_data_name(name)
        if safe is None:
            continue
        content: bytes | None = None
        loose = game_dir.joinpath(*safe.parts)
        if loose.is_file():
            try:
                if loose.stat().st_size <= _DATA_BYTES_LIMIT:
                    content = loose.read_bytes()
            except OSError:
                content = None
        if content is None:
            wanted = safe.as_posix()
            for archive, index in indexed:
                for entry_name, entry in index.items():
                    normalized = entry_name.replace("\\", "/")
                    if normalized == wanted or normalized.endswith(
                        "/" + wanted
                    ):
                        try:
                            content = rpa_extractor.read_entry(
                                archive, entry
                            )
                        except (rpa_extractor.RpaError, OSError):
                            content = None
                        break
                if content is not None:
                    break
        if not content or len(content) > _DATA_BYTES_LIMIT:
            continue
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = content.decode("latin-1", "replace")
        candidates = data_string_candidates(text)
        if candidates:
            used_files += 1
        for source in candidates:
            unit_id = _unit_id_strings(source)
            if unit_id in seen:
                continue
            seen.add(unit_id)
            units.append(
                TranslationUnit(
                    id=unit_id,
                    source=source,
                    status=UnitStatus.PENDING,
                    kind="string",
                    origin=f"game/{safe.as_posix()}",
                    notes="cadena de datos referenciada por el juego",
                )
            )
    if units:
        warnings.append(
            f"datos: {len(units)} cadenas de {used_files} archivos "
            "referenciados por el juego"
        )
    return units




_LANGUAGE_NAMES = {
    "en": "english",
    "es": "spanish",
    "ru": "russian",
    "fr": "french",
    "de": "german",
    "it": "italian",
    "pt": "portuguese",
    "ja": "japanese",
    "ko": "korean",
    "zh": "chinese",
}


def _cyrillic_ratio(units: list[TranslationUnit]) -> float:
    if not units:
        return 0.0
    count = sum(
        1 for unit in units if re.search(r"[\u0400-\u04FF]", unit.source or "")
    )
    return count / len(units)


def _source_language_names(source_lang: str) -> list[str]:
    names = [source_lang]
    full = _LANGUAGE_NAMES.get(source_lang.lower())
    if full and full not in names:
        names.append(full)
    return names


def _literal_value(text: str, span: tuple[int, int]) -> str | None:
    try:
        value = ast.literal_eval(text[span[0] : span[1]])
    except (SyntaxError, ValueError):
        return None
    if isinstance(value, str) and value:
        return value
    return None


def _decode_raw_literal(raw: str) -> str:
    """Interpreta el contenido escapado de un literal de una línea."""
    try:
        value = ast.literal_eval('"' + raw + '"')
    except (SyntaxError, ValueError):
        return raw
    return value if isinstance(value, str) else raw


def source_translation_maps(
    root: Path,
    source_lang: str,
    warnings: list[str],
) -> tuple[
    dict[str, str],
    dict[str, tuple[str, str]],
    dict[str, tuple[str, str]],
    int,
]:
    """Lee `tl/<source_lang>` y devuelve el texto fuente ya traducido.

    Devuelve mapas por identificador de diálogo y por identificador/fuente de
    cadena, más el número de archivos leídos. Se usa cuando el idioma base del
    juego no es el `source_lang` configurado (por ejemplo, base rusa con una
    traducción inglesa incluida en el propio juego).
    """
    game_dir = _script_game_dir(root)
    names = _source_language_names(source_lang)
    texts: list[str] = []
    loose = game_dir / "tl"
    if loose.is_dir():
        for name in names:
            directory = loose / name
            if not directory.is_dir():
                continue
            for path in sorted(directory.rglob("*.rpy")):
                try:
                    texts.append(path.read_text(encoding="utf-8"))
                except OSError:
                    continue
    for archive in find_archives(game_dir):
        try:
            index = rpa_extractor.read_index(archive)
        except (rpa_extractor.RpaError, OSError):
            continue
        for name, entry in index.items():
            normalized = name.replace("\\", "/")
            while normalized.startswith("./"):
                normalized = normalized[2:]
            normalized = normalized.lstrip("/")
            lowered = normalized.lower()
            if lowered.startswith("assets/game/"):
                normalized = normalized[len("assets/game/") :]
            elif lowered.startswith("game/"):
                normalized = normalized[len("game/") :]
            if not normalized.lower().endswith((".rpy", ".rpym")):
                continue
            parts = normalized.split("/")
            if len(parts) < 3 or parts[0].lower() != "tl":
                continue
            if parts[1] not in names and parts[1].casefold() not in {
                item.casefold() for item in names
            }:
                continue
            try:
                texts.append(
                    rpa_extractor.read_entry(archive, entry).decode(
                        "utf-8", "replace"
                    )
                )
            except (rpa_extractor.RpaError, OSError):
                continue
    dialogue: dict[str, str] = {}
    strings_by_id: dict[str, tuple[str, str]] = {}
    strings_by_source: dict[str, tuple[str, str]] = {}
    for text in texts:
        try:
            parsed = tl_parser.parse(text)
        except Exception:
            continue
        for entry in parsed.entries:
            target = _literal_value(text, entry.target_span)
            if target is None:
                continue
            if entry.kind == "dialogue":
                dialogue[entry.unit_id] = target
            else:
                base_source = _decode_raw_literal(entry.source)
                string_id = _unit_id_strings(base_source)
                strings_by_id[string_id] = (base_source, target)
                strings_by_source[base_source] = (base_source, target)
    if texts:
        warnings.append(
            f"fuente: tl/{names[-1]} leído para extraer el texto original "
            f"({len(dialogue)} diálogos, {len(strings_by_id)} cadenas)"
        )
    return dialogue, strings_by_id, strings_by_source, len(texts)


def apply_source_translation(
    units: list[TranslationUnit],
    dialogue: dict[str, str],
    strings_by_id: dict[str, tuple[str, str]],
    strings_by_source: dict[str, tuple[str, str]],
    source_lang: str,
    warnings: list[str],
) -> list[TranslationUnit]:
    """Sustituye el texto base por el del idioma fuente incluido en el juego.

    Las unidades sin traducción al idioma fuente y con texto cirílico se
    omiten: traducirlas con un modelo inglés→español produciría basura. El
    juego mostrará su idioma base en esas líneas.
    """
    if not dialogue and not strings_by_id:
        return units
    if _cyrillic_ratio(units) < 0.2:
        return units
    kept: list[TranslationUnit] = []
    seen: set[str] = set()
    used_strings: set[str] = set()
    overlaid = 0
    dropped = 0
    added_strings = 0
    label = f"fuente tl/{_source_language_names(source_lang)[-1]}"
    for unit in units:
        if unit.kind == "dialogue":
            text = dialogue.get(unit.id)
            if text:
                if unit.source != text:
                    unit.source = text
                    unit.target = None
                    unit.status = UnitStatus.PENDING
                    overlaid += 1
            elif re.search(r"[\u0400-\u04FF]", unit.source or ""):
                dropped += 1
                continue
        else:
            pair = strings_by_id.get(unit.id) or strings_by_source.get(
                unit.source
            )
            if pair:
                used_strings.add(unit.id)
                text = pair[1]
                if text and text != unit.source:
                    unit.mt_source = text
                    unit.target = None
                    unit.status = UnitStatus.PENDING
                    overlaid += 1
            elif re.search(r"[\u0400-\u04FF]", unit.source or ""):
                dropped += 1
                continue
        if unit.id in seen:
            continue
        seen.add(unit.id)
        notes = unit.notes or ""
        if label not in notes:
            unit.notes = f"{notes}; {label}" if notes else label
        kept.append(unit)
    name = _source_language_names(source_lang)[-1]
    for unit_id, (base_text, source_text) in strings_by_id.items():
        if unit_id in used_strings or unit_id in seen:
            continue
        if not base_text or not source_text:
            continue
        seen.add(unit_id)
        kept.append(
            TranslationUnit(
                id=unit_id,
                source=base_text,
                mt_source=source_text,
                status=UnitStatus.PENDING,
                kind="string",
                origin=f"tl/{name}",
                notes=f"cadena solo en tl/{name}",
            )
        )
        added_strings += 1
    if overlaid:
        warnings.append(
            f"fuente: {overlaid} unidades usan el texto de {label}"
        )
    if added_strings:
        warnings.append(
            f"fuente: {added_strings} cadenas solo existen en {label}"
        )
    if dropped:
        warnings.append(
            f"fuente: {dropped} unidades sin texto en {label} se omiten; "
            "esas líneas mostrarán el idioma base"
        )
    return kept

def _source_maps_from_dump(data: Mapping[str, Any]) -> dict[str, Any]:
    dialogue: dict[str, str] = {}
    strings_by_id: dict[str, tuple[str, str]] = {}
    strings_by_source: dict[str, tuple[str, str]] = {}
    files: set[str] = set()
    for item in data.get("translations") or []:
        if not isinstance(item, Mapping):
            continue
        identifier = str(item.get("id") or "")
        source = str(item.get("source") or "")
        if not identifier or not source:
            continue
        safe_id = identifier.replace(".", "_")
        dialogue[f"{safe_id}#0"] = source
        origin = str(item.get("origin") or "")
        if origin:
            files.add(origin)
    for item in data.get("translate_strings") or []:
        if not isinstance(item, Mapping):
            continue
        old = str(item.get("old") or "")
        new = str(item.get("new") or "")
        if not old or not new:
            continue
        string_id = _unit_id_strings(old)
        strings_by_id[string_id] = (old, new)
        strings_by_source[old] = (old, new)
        origin = str(item.get("origin") or "")
        if origin:
            files.add(origin)
    return {
        "dialogue": dialogue,
        "strings_by_id": strings_by_id,
        "strings_by_source": strings_by_source,
        "files": len(files),
    }


def _extract_rpyc_dump(
    root: Path,
    sdk: Path,
    work: Path,
    language: str,
    timeout: float,
    warnings: list[str],
    tolerant_modules: list[str] | None = None,
    source_langs: list[str] | None = None,
    write_dump: bool = True,
) -> tuple[list[TranslationUnit], dict[str, Any]]:
    """Carga .rpyc con el SDK y vuelca diálogo, cadenas y traducciones fuente."""
    dump_root = work / "rpyc_dump"
    if dump_root.exists():
        shutil.rmtree(dump_root)
    game_copy = build_game_copy(root, dump_root, mode="scripts")
    archives = find_archives(_script_game_dir(root))
    if archives:
        _overlay_archive_files(
            archives, game_copy, warnings, announce=False
        )
    if tolerant_modules:
        installed = _install_tolerant_modules(game_copy, tolerant_modules)
        if installed:
            warnings.append(
                "tolerant: módulos de relleno instalados: "
                + ", ".join(installed)
            )
    copy_root = game_copy.parent
    dump_json = work / "rpyc_nodes.json"
    dump_json.unlink(missing_ok=True)
    (game_copy / "zz_linguaforge_dump.rpy").write_text(
        _DUMP_SCRIPT, encoding="utf-8"
    )
    try:
        try:
            run(
                sdk,
                copy_root,
                ["lint"],
                timeout=timeout,
                env_extra={
                    **_HEADLESS_ENV,
                    "LF_DUMP_PATH": str(dump_json),
                    "LF_DUMP_SOURCE_LANGS": json.dumps(
                        list(source_langs or [])
                    ),
                },
            )
        except Exception:
            if not dump_json.is_file() or dump_json.stat().st_size == 0:
                raise
        if not dump_json.is_file() or dump_json.stat().st_size == 0:
            raise RuntimeError("el motor no generó el volcado de nodos .rpyc")
        data = json.loads(dump_json.read_text(encoding="utf-8"))
    finally:
        shutil.rmtree(dump_root, ignore_errors=True)
        dump_json.unlink(missing_ok=True)

    units: list[TranslationUnit] = []
    seen: set[str] = set()
    for item in data.get("say", []):
        identifier = str(item.get("id") or "")
        source = str(item.get("source") or "")
        if not identifier or not source:
            continue
        safe_id = identifier.replace(".", "_")
        unit_id = f"{safe_id}#0"
        if unit_id in seen:
            continue
        seen.add(unit_id)
        who = item.get("who")
        units.append(
            TranslationUnit(
                id=unit_id,
                source=source,
                status=UnitStatus.PENDING,
                kind="dialogue",
                speaker=str(who) if who else None,
                origin=str(item.get("origin") or ""),
                notes="extraído de .rpyc con el motor",
            )
        )
    for item in data.get("translates", []):
        identifier = str(item.get("id") or "")
        source = str(item.get("source") or "")
        if not identifier or not source:
            continue
        safe_id = identifier.replace(".", "_")
        unit_id = f"{safe_id}#0"
        if unit_id in seen:
            continue
        seen.add(unit_id)
        who = item.get("who")
        units.append(
            TranslationUnit(
                id=unit_id,
                source=source,
                status=UnitStatus.PENDING,
                kind="dialogue",
                speaker=str(who) if who else None,
                origin=str(item.get("origin") or ""),
                notes="extraído de Translate .rpyc",
            )
        )

    menus = int(data.get("menus") or 0)
    menu_items = data.get("menu_items") or []
    for item in menu_items:
        source = str(item.get("source") or "")
        if not source:
            continue
        unit_id = _unit_id_strings(source)
        if unit_id in seen:
            continue
        seen.add(unit_id)
        units.append(
            TranslationUnit(
                id=unit_id,
                source=source,
                status=UnitStatus.PENDING,
                kind="string",
                origin=str(item.get("origin") or ""),
                notes="captión de menú extraída de .rpyc",
            )
        )
    string_items = data.get("strings") or []
    for item in string_items:
        source = str(item.get("source") or "")
        if not source:
            continue
        unit_id = _unit_id_strings(source)
        if unit_id in seen:
            continue
        seen.add(unit_id)
        units.append(
            TranslationUnit(
                id=unit_id,
                source=source,
                status=UnitStatus.PENDING,
                kind="string",
                origin=str(item.get("origin") or ""),
                notes=(
                    "nombre del juego extraído de config.name"
                    if item.get("from") == "config"
                    else "cadena _() extraída de "
                    + {
                        "screen": "una pantalla",
                        "ui": "una llamada de interfaz",
                    }.get(str(item.get("from") or ""), "código Python")
                ),
            )
        )
    data_units = _data_units(
        root,
        [str(name) for name in (data.get("data_files") or [])],
        warnings,
    )
    for unit in data_units:
        if unit.id in seen:
            continue
        seen.add(unit.id)
        units.append(unit)
    if string_items:
        warnings.append(
            f"rpyc: {len(string_items)} cadenas _() de código y pantallas"
        )
    if menus:
        warnings.append(
            f"rpyc: {menus} menús detectados; captions como strings, "
            "sin IDs de diálogo"
        )
    if units and write_dump:
        generated = work / "tl_generated" / language
        generated.mkdir(parents=True, exist_ok=True)
        lines: list[str] = []
        for unit in units:
            if unit.kind != "dialogue":
                continue
            who = f"{unit.speaker} " if unit.speaker else ""
            source = json.dumps(unit.source, ensure_ascii=False)
            lines.extend(
                [
                    f"# {unit.origin}",
                    f"translate {language} {unit.id.split('#', 1)[0]}:",
                    "",
                    f"    # {who}{source}",
                    f"    {who}{source}",
                    "",
                ]
            )
        (generated / "rpyc_dump.rpy").write_text(
            "\n".join(lines).rstrip("\n") + "\n", encoding="utf-8"
        )
    return units, _source_maps_from_dump(data)


def _extract_rpyc_units(
    root: Path,
    sdk: Path,
    work: Path,
    language: str,
    timeout: float,
    warnings: list[str],
    tolerant_modules: list[str] | None = None,
    source_langs: list[str] | None = None,
) -> list[TranslationUnit]:
    """Carga .rpyc con el SDK y devuelve los nodos de diálogo y cadenas."""
    units, _maps = _extract_rpyc_dump(
        root,
        sdk,
        work,
        language,
        timeout,
        warnings,
        tolerant_modules=tolerant_modules,
        source_langs=source_langs,
    )
    return units


_DATA_SUFFIXES = (
    ".txt",
    ".json",
    ".csv",
    ".ini",
    ".dat",
    ".yaml",
    ".yml",
    ".cfg",
    ".conf",
    ".poem",
)


def _copy_game_python(source_game: Path, destination_game: Path) -> None:
    """Copia paquetes Python propios del juego a la copia de extracción."""
    packages = source_game / "python-packages"
    if packages.is_dir():
        shutil.copytree(
            packages,
            destination_game / "python-packages",
            dirs_exist_ok=True,
        )
    for path in source_game.iterdir():
        if path.is_file() and path.suffix.lower() in {".py", ".pyc", ".pyo"}:
            shutil.copy2(path, destination_game / path.name)



_STUB_SOURCE = r"""
__version__ = "0"

class _LinguaForgeStub(object):
    def __getattr__(self, name):
        return _LinguaForgeStub()

    def __call__(self, *args, **kwargs):
        return _LinguaForgeStub()

    def __iter__(self):
        return iter(())

    def __bool__(self):
        return False

def __getattr__(name):
    return _LinguaForgeStub()
"""


def _install_tolerant_modules(
    game_dir: Path, modules: list[str]
) -> list[str]:
    """Crea módulos de relleno SOLO dentro de la copia de extracción."""
    installed: list[str] = []
    root = game_dir / "python-packages"
    for module in modules:
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_.]*$", module):
            continue
        parts = module.split(".")
        target = root.joinpath(*parts)
        if len(parts) == 1:
            target = target.with_suffix(".py")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(_STUB_SOURCE, encoding="utf-8")
        else:
            target.mkdir(parents=True, exist_ok=True)
            init = target / "__init__.py"
            init.write_text(_STUB_SOURCE, encoding="utf-8")
            parent = root
            for part in parts[:-1]:
                parent = parent / part
                parent.mkdir(parents=True, exist_ok=True)
                init_parent = parent / "__init__.py"
                if (
                    not init_parent.exists()
                    and not (parent / "__init__.pyc").exists()
                ):
                    init_parent.write_text(_STUB_SOURCE, encoding="utf-8")
        installed.append(module)
    return installed


def _extract_from_rpa(
    sdk: Path,
    work: Path,
    warning_game_dir: Path,
    archives: list[Path],
    language: str,
    timeout: float,
    warnings: list[str],
    source_game: Path | None = None,
    tolerant_modules: list[str] | None = None,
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
                suffixes=(".rpy", ".rpyc", ".rpym", ".rpymc", *_DATA_SUFFIXES),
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
        target_tl = game_dir / "tl" / language
        if target_tl.exists():
            shutil.rmtree(target_tl)
        if source_game is not None:
            _copy_game_python(source_game, game_dir)
        if tolerant_modules:
            installed = _install_tolerant_modules(game_dir, tolerant_modules)
            if installed:
                warnings.append(
                    "tolerant: módulos de relleno instalados: "
                    + ", ".join(installed)
                )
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


def _populate_dialogue_context(units: list[TranslationUnit]) -> None:
    """Añade una ventana de escena (dos líneas antes y una después).

    Se reinicia al cambiar de archivo para no mezclar escenas distintas. Es
    contexto para modelos tipo LLM; los proveedores NMT lo ignoran.
    """
    previous: list[str] = []
    origin: str | None = None
    for unit in units:
        if unit.kind != "dialogue":
            continue
        if unit.origin != origin:
            previous = []
            origin = unit.origin
        unit.context_prev = "\n".join(previous[-2:]) or None
        previous.append(unit.source)
    following: str | None = None
    origin = None
    for unit in reversed(units):
        if unit.kind != "dialogue":
            continue
        if unit.origin != origin:
            following = None
            origin = unit.origin
        unit.context_next = following
        following = unit.source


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
        cli_path=options.get("sdk") or options.get("sdk_path") or None,
        config_path=options.get("config_path"),
    )
    language = str(options.get("language_name", "spanish"))
    source_lang = str(options.get("source_lang") or "en")
    source_langs = _source_language_names(source_lang)
    timeout = float(options.get("timeout", 900))
    copy_mode = str(options.get("copy_mode", "scripts"))
    link_threshold = int(options.get("link_threshold", 50_000_000))
    include_common = bool(options.get("include_common", True))
    tolerant_modules = [
        str(item) for item in (options.get("tolerant_modules") or [])
    ]

    game_dir = _script_game_dir(root)
    archives = find_archives(game_dir)
    warnings: list[str] = [
        FONT_WARNING,
    ]

    game_copy = build_game_copy(
        root,
        work / "game_copy",
        mode=copy_mode,
        link_threshold=link_threshold,
    )
    if archives:
        _overlay_archive_files(archives, game_copy, warnings)
    if tolerant_modules:
        installed = _install_tolerant_modules(game_copy, tolerant_modules)
        if installed:
            warnings.append(
                "tolerant: módulos de relleno instalados: "
                + ", ".join(installed)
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

    rpyc_sources: dict[str, Any] = {}
    rpyc_dumped = False
    if _loose_rpyc_primary(game_dir, archives):
        try:
            extra_units, rpyc_sources = _extract_rpyc_dump(
                root,
                sdk,
                work,
                language,
                timeout,
                warnings,
                tolerant_modules=tolerant_modules,
                source_langs=source_langs,
            )
        except Exception as exc:
            warnings.append(f"rpyc: no se pudo volcar el AST: {exc}")
        else:
            rpyc_dumped = True
            for unit in extra_units:
                if unit.id in seen:
                    continue
                origin = (unit.origin or "").replace("\\", "/")
                if (
                    not include_common
                    and origin.startswith("renpy/common/")
                ):
                    continue
                seen.add(unit.id)
                units.append(unit)

    screen_added = 0
    try:
        screen_literals = extract_screen_literals_from_rpy(game_copy)
    except Exception as exc:
        warnings.append(f"pantallas: no se pudieron leer: {exc}")
        screen_literals = []
    for source, origin, line in screen_literals:
        unit_id = _unit_id_strings(source)
        if unit_id in seen:
            continue
        seen.add(unit_id)
        screen_added += 1
        units.append(
            TranslationUnit(
                id=unit_id,
                source=source,
                target=None,
                status=UnitStatus.PENDING,
                provider=None,
                kind="string",
                origin=f"{origin}:{line}",
                notes="cadena de pantalla (.rpy)",
            )
        )
    if screen_added:
        warnings.append(
            f"pantallas: {screen_added} cadenas sin _() extraídas"
        )

    if units and _cyrillic_ratio(units) >= 0.2:
        try:
            dialogue, by_id, by_source, _files = source_translation_maps(
                root, source_lang, warnings
            )
        except Exception as exc:
            warnings.append(f"fuente: no se pudo leer tl/{source_lang}: {exc}")
            dialogue, by_id, by_source = {}, {}, {}
        if not dialogue and not by_id and not rpyc_dumped:
            try:
                _ignored, dumped_sources = _extract_rpyc_dump(
                    root,
                    sdk,
                    work,
                    language,
                    timeout,
                    warnings,
                    tolerant_modules=tolerant_modules,
                    source_langs=source_langs,
                    write_dump=False,
                )
            except Exception as exc:
                warnings.append(
                    f"fuente: no se pudo leer tl/{source_lang} desde "
                    f".rpyc: {exc}"
                )
            else:
                rpyc_sources = dumped_sources
        rpyc_dialogue = rpyc_sources.get("dialogue") or {}
        rpyc_by_id = rpyc_sources.get("strings_by_id") or {}
        rpyc_by_source = rpyc_sources.get("strings_by_source") or {}
        if rpyc_dialogue or rpyc_by_id:
            for key, value in rpyc_dialogue.items():
                dialogue.setdefault(key, value)
            for key, value in rpyc_by_id.items():
                by_id.setdefault(key, value)
            for key, value in rpyc_by_source.items():
                by_source.setdefault(key, value)
            warnings.append(
                f"fuente: tl/{source_langs[-1]} (.rpyc) leído para extraer "
                f"el texto original ({len(rpyc_dialogue)} diálogos, "
                f"{len(rpyc_by_id)} cadenas)"
            )
        if not dialogue and not by_id:
            warnings.append(
                "fuente: el texto base no parece estar en "
                f"{source_lang} y no se encontró tl/{source_lang}; "
                "revisa source_lang o añade la traducción de origen"
            )
        units = apply_source_translation(
            units, dialogue, by_id, by_source, source_lang, warnings
        )

    _populate_dialogue_context(units)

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
        tail = "\n".join(completed.stderr.splitlines()[-3:]).strip()
        if tail:
            warnings.append(f"SDK: {tail[:500]}")

    return ExtractionResult(units=units, warnings=warnings)
