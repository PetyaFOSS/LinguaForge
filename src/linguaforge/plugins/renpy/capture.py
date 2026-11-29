"""Captura de textos sin traducir durante una partida y su cosecha."""

from __future__ import annotations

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
SCHEMA = 1

_TAG_RE = re.compile(r"\{[^{}]*\}|\[[^\[\]]*\]")
_LETTER_RE = re.compile(r"[^\W\d_]", re.UNICODE)


def capture_script() -> str:
    """Código compatible con Python 2.7 y 3 que envuelve translate_string."""
    return r'''# Archivo generado por LinguaForge: modo de captura.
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
    tl_root = game_root / "game" / "tl"
    if not tl_root.is_dir():
        return old, new
    for path in sorted(tl_root.rglob("*.rpy")):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        parsed = tl_parser.parse(text)
        for entry in parsed.entries:
            old.add(entry.source)
            start, end = entry.target_span
            target = text[start:end]
            if len(target) >= 2 and target[:1] in ("\"", "'"):
                target = target[1:-1]
            if target:
                new.add(target)
    return old, new


def harvest_units(
    project_root: Path | str,
    units: Iterable[TranslationUnit],
    strings: Iterable[str],
) -> tuple[list[TranslationUnit], dict[str, object]]:
    """Filtra una captura y devuelve las unidades nuevas."""
    root = Path(project_root)
    existing = list(units)
    known_old = {unit.source for unit in existing}
    known_new = {
        unit.target for unit in existing if unit.target is not None
    }
    tl_old, tl_new = _tl_strings(root)
    known_old.update(tl_old)
    known_new.update(tl_new)

    reasons: Counter[str] = Counter()
    seen: set[str] = set()
    added: list[TranslationUnit] = []
    read = 0
    for raw in strings:
        read += 1
        text = raw.strip()
        if not text:
            reasons["vacía"] += 1
            continue
        if text in seen:
            reasons["duplicada"] += 1
            continue
        seen.add(text)
        if text in known_old:
            reasons["ya extraída"] += 1
            continue
        if text in known_new:
            reasons["ya traducida"] += 1
            continue
        without_tags = _TAG_RE.sub("", text).strip()
        if not without_tags:
            reasons["solo etiquetas"] += 1
            continue
        if not _LETTER_RE.search(without_tags):
            reasons["solo números/puntuación"] += 1
            continue
        digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]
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
