"""Captura de textos sin traducir durante una partida y su cosecha."""

from __future__ import annotations

import ast
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Iterable

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.plugins.renpy import tl_parser

CAPTURE_FILE = "zz_linguaforge_capture.json"
CAPTURE_SCRIPT = "zz_linguaforge_capture.rpy"
CAPTURE_MARKER = "# Archivo generado por LinguaForge: modo de captura."
SCHEMA = 1

_TAG_RE = re.compile(r"\{[^{}]*\}|\[[^\[\]]*\]")
_LETTER_RE = re.compile(r"[^\W\d_]", re.UNICODE)
_IMAGE_NOT_FOUND_RE = re.compile(r"^Image\s+['\"].+['\"]\s+not found\.$", re.IGNORECASE)
_DATE_TAG_RE = re.compile(
    r"\{#(?:file_time|month_short|month|weekday_short|weekday|date|time)\}",
    re.IGNORECASE,
)
_COUNTER_RE = re.compile(r"^\s*\d+\s*/\s*\d+\s*$")
_DATE_RE = re.compile(r"^\s*[\d/:.,+\-]+\s*$")
_SPANISH_WORDS = {
    "el", "la", "los", "las", "de", "que", "y", "en", "un", "una", "es",
    "por", "para", "con", "se", "del", "al", "lo", "como", "más", "pero",
    "sus", "le", "ya", "este", "esta", "entre", "cuando", "muy", "sin",
    "sobre", "también", "me", "hasta", "hay", "donde", "quien", "desde",
    "todo", "nos", "durante", "todos", "uno", "les", "ni", "contra",
    "otros", "ese", "eso", "ellos", "esto", "mi", "mis", "tú", "te", "ti",
    "tu", "tus", "ellas", "nuestro", "nuestra", "vuestro", "vuestra",
    "está", "están", "ser", "son", "fue", "era", "tiene", "tienen",
    "puede", "pueden", "cómo", "qué", "quién", "cuál", "cuando", "donde",
}

_MONTHS = {
    "January": "enero", "February": "febrero", "March": "marzo",
    "April": "abril", "May": "mayo", "June": "junio", "July": "julio",
    "August": "agosto", "September": "septiembre", "October": "octubre",
    "November": "noviembre", "December": "diciembre",
}
_WEEKDAYS = {
    "Monday": "lunes", "Tuesday": "martes", "Wednesday": "miércoles",
    "Thursday": "jueves", "Friday": "viernes", "Saturday": "sábado",
    "Sunday": "domingo",
}
_MONTHS_SHORT = {
    "January": "ene", "February": "feb", "March": "mar",
    "April": "abr", "May": "may", "June": "jun", "July": "jul",
    "August": "ago", "September": "sep", "October": "oct",
    "November": "nov", "December": "dic",
    "Jan": "ene", "Feb": "feb", "Mar": "mar", "Apr": "abr",
    "Jun": "jun", "Jul": "jul", "Aug": "ago", "Sep": "sep",
    "Oct": "oct", "Nov": "nov", "Dec": "dic",
}
_WEEKDAYS_SHORT = {
    "Monday": "lun", "Tuesday": "mar", "Wednesday": "mié",
    "Thursday": "jue", "Friday": "vie", "Saturday": "sáb",
    "Sunday": "dom",
    "Mon": "lun", "Tue": "mar", "Wed": "mié", "Thu": "jue",
    "Fri": "vie", "Sat": "sáb", "Sun": "dom",
}


def normalize_for_match(value: str) -> str:
    """Normaliza para comparar: comillas exteriores, espacios y etiquetas."""
    text = value.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        text = text[1:-1].strip()
    text = _TAG_RE.sub("", text)
    return re.sub(r"\s+", " ", text).strip().casefold()


def _looks_spanish(value: str) -> bool:
    text = normalize_for_match(value)
    if re.search(r"[¿¡áéíóúüñÁÉÍÓÚÜÑ]", text):
        return True
    words = set(re.findall(r"[a-záéíóúüñ]+", text))
    return bool(words & _SPANISH_WORDS)


def _looks_glitch(value: str) -> bool:
    text = normalize_for_match(value)
    if not text:
        return False
    letters = sum(1 for char in text if char.isalpha())
    visible = sum(1 for char in text if not char.isspace())
    return visible >= 4 and letters / visible < 0.45


def fix_tagged_date(source: str, target: str) -> str:
    """Restaura el nombre del mes/día si el MT dejó solo la etiqueta."""
    for tag, names in (
        ("{#month}", _MONTHS),
        ("{#month_short}", _MONTHS_SHORT),
        ("{#weekday}", _WEEKDAYS),
        ("{#weekday_short}", _WEEKDAYS_SHORT),
    ):
        if tag not in source or tag not in target:
            continue
        source_tail = source.split(tag, 1)[1]
        name = None
        for english, spanish in names.items():
            if source_tail.lstrip().startswith(english):
                name = spanish
                break
        if name is None:
            continue
        position = target.find(tag) + len(tag)
        tail = target[position:]
        if not _LETTER_RE.search(tail):
            target = target[:position] + name + tail
    return target


def find_capture(
    game_path: Path | str,
    project_root: Path | str | None = None,
) -> tuple[Path | None, list[Path]]:
    """Busca la captura en las rutas habituales, sin ejecutar el juego."""
    game = Path(game_path).expanduser()
    root = game.parent if game.name == "game" else game
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", root.name)
    copy = root.parent / f"{safe}_linguaforge_es"
    candidates: list[Path] = [
        game / CAPTURE_FILE,
        root / "game" / CAPTURE_FILE,
        root / CAPTURE_FILE,
        game / "saves" / CAPTURE_FILE,
        root / "game" / "saves" / CAPTURE_FILE,
        copy / "game" / CAPTURE_FILE,
        copy / CAPTURE_FILE,
        copy / "game" / "saves" / CAPTURE_FILE,
    ]
    if project_root is not None:
        project = Path(project_root)
        candidates.extend(
            [
                project / CAPTURE_FILE,
                project / "workspace" / CAPTURE_FILE,
            ]
        )
    seen: set[Path] = set()
    tried: list[Path] = []
    for candidate in candidates:
        resolved = candidate.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        tried.append(candidate)
        if candidate.is_file():
            return candidate, tried
    return None, tried


def capture_script() -> str:
    """Código compatible con Python 2.7 y 3 que envuelve translate_string."""
    return CAPTURE_MARKER + r'''
init 999 python:
    import io
    import json
    import os

    try:
        _lf_string_types = (basestring,)
    except NameError:
        _lf_string_types = (str,)

    _lf_capture_file = os.path.join(
        renpy.config.gamedir, "zz_linguaforge_capture.json"
    )
    _lf_capture_strings = set()
    _lf_capture_dirty = [False]

    def _lf_capture_load():
        try:
            with io.open(_lf_capture_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("schema") == 1:
                for item in data.get("strings", []):
                    if isinstance(item, _lf_string_types) and item:
                        _lf_capture_strings.add(item)
        except Exception:
            pass

    def _lf_capture_text(value):
        if isinstance(value, bytes):
            try:
                return value.decode("utf-8")
            except Exception:
                return value.decode("latin-1", "replace")
        if isinstance(value, _lf_string_types):
            return value
        return None

    def _lf_capture_flush():
        if not _lf_capture_dirty[0]:
            return
        try:
            values = sorted(_lf_capture_strings)
            language = renpy.game.preferences.language
            if language is None:
                language = "None"
            data = {
                "schema": 1,
                "language": language,
                "strings": values,
            }
            temporary = _lf_capture_file + ".tmp"
            with io.open(temporary, "w", encoding="utf-8") as f:
                f.write(json.dumps(data, ensure_ascii=False, indent=2))
                f.write(u"\n")
                f.flush()
                try:
                    os.fsync(f.fileno())
                except Exception:
                    pass
            try:
                if os.path.exists(_lf_capture_file):
                    os.remove(_lf_capture_file)
            except Exception:
                pass
            os.rename(temporary, _lf_capture_file)
            _lf_capture_dirty[0] = False
        except Exception:
            pass

    _lf_capture_original = renpy.translation.translate_string

    def _lf_capture_translate(value, *args, **kwargs):
        try:
            text = _lf_capture_text(value)
            if text:
                if text not in _lf_capture_strings:
                    _lf_capture_strings.add(text)
                    _lf_capture_dirty[0] = True
        except Exception:
            pass
        return _lf_capture_original(value, *args, **kwargs)

    _lf_capture_load()
    renpy.translation.translate_string = _lf_capture_translate
    try:
        renpy.exports.translate_string = _lf_capture_translate
    except Exception:
        pass
    try:
        if hasattr(renpy, "translate_string"):
            renpy.translate_string = _lf_capture_translate
    except Exception:
        pass

    for _lf_callback_list in (
        getattr(renpy.config, "periodic_callbacks", None),
        getattr(renpy.config, "interact_callbacks", None),
        getattr(renpy.config, "quit_callbacks", None),
        getattr(renpy.config, "at_exit_callbacks", None),
    ):
        try:
            if _lf_callback_list is not None:
                _lf_callback_list.append(_lf_capture_flush)
        except Exception:
            pass
'''


def remove_capture_files(
    game_root: Path | str, *, dry_run: bool = False
) -> list[Path]:
    """Retira una captura generada por LinguaForge, solo si es nuestra."""
    root = Path(game_root)
    game = root / "game" if (root / "game").is_dir() else root
    script = game / CAPTURE_SCRIPT
    if not script.is_file():
        return []
    try:
        text = script.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return []
    if not text.startswith(CAPTURE_MARKER):
        return []
    candidates = [
        script,
        game / (CAPTURE_SCRIPT + "c"),
        game / CAPTURE_FILE,
    ]
    existing = [path for path in candidates if path.is_file()]
    if not existing or dry_run:
        return existing
    removed: list[Path] = []
    for path in existing:
        try:
            path.unlink()
        except OSError:
            continue
        removed.append(path)
    return removed


def load_capture(path: Path | str) -> list[str]:
    """Lee una captura JSON y devuelve sus cadenas."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("captura con esquema no soportado")
    strings = data.get("strings")
    if not isinstance(strings, list):
        raise ValueError("la captura no contiene una lista 'strings'")
    return [item for item in strings if isinstance(item, str)]


def _tl_strings(game_root: Path) -> tuple[set[str], set[str]]:
    old: set[str] = set()
    new: set[str] = set()
    root = Path(game_root)
    game = root / "game" if (root / "game").is_dir() else root
    tl_root = game / "tl"
    if not tl_root.is_dir():
        return old, new
    for path in sorted(tl_root.rglob("*.rpy")):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        parsed = tl_parser.parse(text)
        for entry in parsed.entries:
            source = entry.source
            try:
                decoded_source = ast.literal_eval('"' + source + '"')
            except (SyntaxError, ValueError):
                decoded_source = source
            if isinstance(decoded_source, str):
                source = decoded_source
            old.add(source)
            start, end = entry.target_span
            target = text[start:end]
            if len(target) >= 2 and target[:1] in ("\"", "'"):
                try:
                    decoded = ast.literal_eval(target)
                    if isinstance(decoded, str):
                        target = decoded
                    else:
                        target = target[1:-1]
                except (SyntaxError, ValueError):
                    target = target[1:-1]
            if target:
                new.add(target)
    return old, new


def harvest_units(
    project_root: Path | str,
    units: Iterable[TranslationUnit],
    strings: Iterable[str],
    *,
    include_uncertain: bool = False,
) -> tuple[list[TranslationUnit], dict[str, object]]:
    """Filtra una captura y devuelve las unidades nuevas."""
    root = Path(project_root)
    existing = list(units)
    known_old = {normalize_for_match(unit.source) for unit in existing}
    known_new = {
        normalize_for_match(unit.target)
        for unit in existing
        if unit.target is not None
    }
    tl_old, tl_new = _tl_strings(root)
    known_old.update(normalize_for_match(value) for value in tl_old)
    known_new.update(normalize_for_match(value) for value in tl_new)

    reasons: Counter[str] = Counter()
    seen: set[str] = set()
    added: list[TranslationUnit] = []
    read = 0
    for raw in strings:
        read += 1
        text = raw.strip()
        key = normalize_for_match(text)
        if not key:
            reasons["vacía/solo etiquetas"] += 1
            continue
        if key in seen:
            reasons["duplicada"] += 1
            continue
        seen.add(key)
        if key in known_old:
            reasons["ya extraída"] += 1
            continue
        if key in known_new:
            reasons["ya traducida"] += 1
            continue
        if _IMAGE_NOT_FOUND_RE.match(text):
            reasons["mensaje de imagen"] += 1
            continue
        if _COUNTER_RE.match(text) or _DATE_RE.match(text):
            reasons["número/fecha/contador"] += 1
            continue
        if _DATE_TAG_RE.search(text):
            reasons["fecha formateada"] += 1
            continue
        if not _LETTER_RE.search(key):
            reasons["solo números/símbolos"] += 1
            continue
        if _looks_spanish(text):
            if not include_uncertain:
                reasons["probablemente español"] += 1
                continue
        if _looks_glitch(text):
            if not include_uncertain:
                reasons["glitch/símbolos"] += 1
                continue
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
        unit_id = f"capture_{digest}"
        if any(unit.id == unit_id for unit in added):
            reasons["duplicada"] += 1
            continue
        added.append(
            TranslationUnit(
                id=unit_id,
                source=text,
                kind="string",
                status=UnitStatus.PENDING,
                origin="capture",
                notes="texto capturado durante la partida",
            )
        )

    return existing + added, {
        "read": read,
        "filtered": dict(reasons),
        "new": len(added),
        "total": len(existing) + len(added),
    }
