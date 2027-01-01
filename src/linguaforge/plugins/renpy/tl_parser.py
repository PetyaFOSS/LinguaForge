"""Tokenizador y serializador de archivos de traducción `.rpy`."""

from __future__ import annotations

import bisect
import hashlib
import re
from dataclasses import dataclass, field

from linguaforge.core.errors import InjectionError

_HEADER_RE = re.compile(r"^\ufeff?\s*translate\s+(\S+)\s+([^:\s]+):\s*$")
_ORIGIN_RE = re.compile(r"^\ufeff?\s*#\s*(\S+:\d+)\s*$")
_STATEMENT_COMMENT_RE = re.compile(r"^\s*#\s*")


@dataclass(slots=True)
class ParsedEntry:
    """Una unidad localizada dentro de un archivo de traducción."""

    unit_id: str
    kind: str
    source: str
    speaker: str | None
    origin: str | None
    target_span: tuple[int, int]
    context_prev: str | None = None
    line: int = 0


@dataclass(slots=True)
class ParsedFile:
    """Archivo parseado: texto original, entradas y warnings."""

    text: str
    entries: list[ParsedEntry] = field(default_factory=list)
    targets: dict[str, str] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def set_target(self, unit_id: str, target: str) -> None:
        """Fija el target de una unidad; las `old` duplicadas lo comparten."""
        self.targets[unit_id] = target

    def serialize(self) -> str:
        """Reconstruye el archivo, cambiando solo los targets fijados."""
        if not self.targets:
            return self.text

        replacements: list[tuple[int, int, str, str]] = []
        for entry in self.entries:
            target = self.targets.get(entry.unit_id)
            if target is None:
                continue
            replacements.append(
                (
                    entry.target_span[0],
                    entry.target_span[1],
                    _serialize_target(target, entry.unit_id),
                    entry.unit_id,
                )
            )

        replacements.sort(key=lambda item: item[0], reverse=True)
        output = self.text
        previous_start = len(output)
        for start, end, replacement, unit_id in replacements:
            if end > previous_start:
                raise InjectionError(
                    f"spans de destino solapados en la unidad {unit_id}"
                )
            output = output[:start] + replacement + output[end:]
            previous_start = start
        return output


@dataclass(slots=True)
class _Literal:
    start: int
    end: int
    content: str


def quote_renpy_literal(value: str, unit_id: str | None = None) -> str:
    """Devuelve un literal Ren'Py de una sola línea que evalúa a `value`.

    Ren'Py interpreta los `old`/`new` con ``compile(..., "eval")``, así que se
    usan escapes de Python. Los caracteres de control se escapan para que el
    archivo siempre tenga una sola línea física.
    """
    label = f" de la unidad {unit_id}" if unit_id else ""
    if "\x00" in value:
        raise InjectionError(f"texto no serializable{label}: contiene NUL")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise InjectionError(
            f"texto no serializable{label}: no es UTF-8 válido"
        ) from exc

    parts: list[str] = []
    for char in value:
        code = ord(char)
        if char == "\\":
            parts.append("\\\\")
        elif char == '"':
            parts.append('\\"')
        elif char == "\n":
            parts.append("\\n")
        elif char == "\r":
            parts.append("\\r")
        elif char == "\t":
            parts.append("\\t")
        elif code < 0x20 or code == 0x7F or 0x80 <= code <= 0x9F:
            parts.append(f"\\x{code:02x}")
        elif code in (0x2028, 0x2029):
            parts.append(f"\\u{code:04x}")
        else:
            parts.append(char)
    return '"' + "".join(parts) + '"'


def _serialize_target(target: str, unit_id: str) -> str:
    return quote_renpy_literal(target, unit_id)


def _parse_literal(text: str, start: int) -> _Literal | None:
    quote = text[start]
    triple = text.startswith(quote * 3, start)
    delimiter = quote * 3 if triple else quote
    content_start = start + len(delimiter)
    index = content_start

    while index < len(text):
        if text[index] == "\\":
            index += 2
            continue
        if text.startswith(delimiter, index):
            return _Literal(
                start=start,
                end=index + len(delimiter),
                content=text[content_start:index],
            )
        if not triple and text[index] == "\n":
            return None
        index += 1
    return None


def _find_literal(text: str, start: int) -> _Literal | None:
    index = start
    while index < len(text):
        char = text[index]
        if char in {'"', "'"}:
            return _parse_literal(text, index)
        if char == "\n":
            return None
        index += 1
    return None


def _line_starts(text: str) -> list[int]:
    starts = [0]
    for index, char in enumerate(text):
        if char == "\n":
            starts.append(index + 1)
    return starts


def _line_index(starts: list[int], offset: int) -> int:
    return max(0, bisect.bisect_right(starts, offset) - 1)


def _line_content(text: str, starts: list[int], index: int) -> str:
    start = starts[index]
    end = starts[index + 1] if index + 1 < len(starts) else len(text)
    return text[start:end].rstrip("\r\n")


def _mark_range(consumed: set[int], starts: list[int], start: int, end: int) -> None:
    first = _line_index(starts, start)
    last = _line_index(starts, max(start, end - 1))
    consumed.update(range(first, last + 1))


def _mark_line(
    consumed: set[int],
    starts: list[int],
    index: int,
    text_length: int,
) -> None:
    """Marca una línea completa como conservada."""
    end = starts[index + 1] if index + 1 < len(starts) else text_length
    _mark_range(consumed, starts, starts[index], end)


def _speaker_from_prefix(prefix: str) -> str | None:
    words = prefix.strip().split()
    if not words or words[0] == "extend":
        return None
    return words[0]


_NON_DIALOGUE_KEYWORDS = {
    "voice", "play", "queue", "stop", "show", "scene", "with", "window",
    "camera", "pause", "call", "jump", "python", "if", "while", "for",
    "define", "init", "return", "menu", "label", "transform", "image",
    "style", "screen", "default", "nvl", "$",
}


def _dialogue_literal(text: str, starts: list[int], line_index: int) -> _Literal | None:
    """Devuelve el literal de una línea activa de diálogo, si lo es."""
    literal = _find_literal(text, starts[line_index])
    if literal is None:
        return None
    prefix = text[starts[line_index] : literal.start].strip()
    if not prefix:
        return literal
    if prefix.startswith("$") or "=" in prefix:
        return None
    words = prefix.split()
    if words and words[0].lower() in _NON_DIALOGUE_KEYWORDS:
        return None
    return literal


def _unit_id_strings(source: str) -> str:
    digest = hashlib.sha1(source.encode("utf-8")).hexdigest()[:10]
    return f"strings#{digest}"


def parse(text: str) -> ParsedFile:
    """Parsea un archivo de traducción conservando todo lo desconocido."""
    starts = _line_starts(text)
    parsed = ParsedFile(text=text)

    origins: list[str | None] = []
    current_origin: str | None = None
    for index in range(len(starts)):
        content = _line_content(text, starts, index)
        match = _ORIGIN_RE.match(content)
        if match is not None:
            current_origin = match.group(1)
        origins.append(current_origin)

    headers: list[tuple[int, str]] = []
    for index in range(len(starts)):
        content = _line_content(text, starts, index)
        match = _HEADER_RE.match(content)
        if match is not None:
            headers.append((index, match.group(2)))

    previous_dialogue: str | None = None

    for header_position, (header_index, label) in enumerate(headers):
        block_end = (
            starts[headers[header_position + 1][0]]
            if header_position + 1 < len(headers)
            else len(text)
        )
        block_start = starts[header_index + 1] if header_index + 1 < len(starts) else len(text)
        consumed: set[int] = {header_index}

        if label == "strings":
            index = header_index + 1
            while index < len(starts) and starts[index] < block_end:
                content = _line_content(text, starts, index)
                if re.match(r"^\s*old\b", content):
                    old_literal = _find_literal(
                        text,
                        starts[index] + content.find("old") + len("old"),
                    )
                    if old_literal is None:
                        parsed.warnings.append(
                            f"línea {index + 1}: old sin cadena; se conserva"
                        )
                        index += 1
                        continue

                    _mark_range(consumed, starts, starts[index], old_literal.end)
                    next_index = _line_index(starts, old_literal.end - 1) + 1
                    new_literal: _Literal | None = None
                    new_index = next_index
                    while new_index < len(starts) and starts[new_index] < block_end:
                        candidate = _line_content(text, starts, new_index)
                        if re.match(r"^\s*new\b", candidate):
                            new_literal = _find_literal(
                                text,
                                starts[new_index] + candidate.find("new") + len("new"),
                            )
                            break
                        if candidate.strip() and not candidate.lstrip().startswith("#"):
                            break
                        new_index += 1

                    if new_literal is None:
                        parsed.warnings.append(
                            f"línea {index + 1}: old sin new; se conserva"
                        )
                        index = next_index
                        continue

                    _mark_range(consumed, starts, starts[new_index], new_literal.end)
                    source = old_literal.content
                    parsed.entries.append(
                        ParsedEntry(
                            unit_id=_unit_id_strings(source),
                            kind="string",
                            source=source,
                            speaker=None,
                            origin=origins[index],
                            target_span=(new_literal.start, new_literal.end),
                            line=index + 1,
                        )
                    )
                    index = _line_index(starts, new_literal.end - 1) + 1
                    continue
                index += 1
        else:
            index = header_index + 1
            statement_number = 0
            while index < len(starts) and starts[index] < block_end:
                content = _line_content(text, starts, index)
                if not _STATEMENT_COMMENT_RE.match(content):
                    index += 1
                    continue

                hash_offset = starts[index] + content.find("#")
                source_literal = _find_literal(text, hash_offset + 1)
                if source_literal is None:
                    index += 1
                    continue

                candidate_index = index
                candidate_hash = hash_offset
                candidate_literal = source_literal
                next_index = _line_index(starts, source_literal.end - 1) + 1
                while next_index < len(starts) and starts[next_index] < block_end:
                    candidate = _line_content(text, starts, next_index)
                    if not candidate.strip():
                        next_index += 1
                        continue
                    if candidate.lstrip().startswith("#"):
                        comment_pos = candidate.find("#")
                        comment_hash = starts[next_index] + comment_pos
                        comment_literal = _find_literal(
                            text, comment_hash + 1
                        )
                        if comment_literal is not None:
                            comment_prefix = text[
                                comment_hash + 1 : comment_literal.start
                            ]
                            if ":" not in comment_prefix:
                                candidate_index = next_index
                                candidate_hash = comment_hash
                                candidate_literal = comment_literal
                        next_index = (
                            _line_index(
                                starts, comment_literal.end - 1
                            )
                            + 1
                            if comment_literal is not None
                            else next_index + 1
                        )
                        continue
                    break

                source_literal = candidate_literal
                hash_offset = candidate_hash
                index = candidate_index
                _mark_range(consumed, starts, starts[index], source_literal.end)
                next_index = _line_index(starts, source_literal.end - 1) + 1
                while next_index < len(starts) and starts[next_index] < block_end:
                    candidate = _line_content(text, starts, next_index)
                    if not candidate.strip() or candidate.lstrip().startswith("#"):
                        next_index += 1
                        continue
                    break

                if next_index >= len(starts) or starts[next_index] >= block_end:
                    parsed.warnings.append(
                        f"línea {index + 1}: comentario sin línea activa; se conserva"
                    )
                    index = next_index
                    continue

                first_active_index = next_index
                target_literal: _Literal | None = None
                while next_index < len(starts) and starts[next_index] < block_end:
                    candidate = _line_content(text, starts, next_index)
                    if (
                        not candidate.strip()
                        or candidate.lstrip().startswith("#")
                    ):
                        next_index += 1
                        continue
                    target_literal = _dialogue_literal(
                        text, starts, next_index
                    )
                    if target_literal is not None:
                        break
                    _mark_line(consumed, starts, next_index, len(text))
                    next_index += 1

                if target_literal is None:
                    parsed.warnings.append(
                        f"línea {first_active_index + 1}: línea activa sin "
                        "cadena; se conserva"
                    )
                    index = next_index
                    continue

                prefix = text[hash_offset + 1 : source_literal.start]
                source = source_literal.content
                unit_id = f"{label}#{statement_number}"
                parsed.entries.append(
                    ParsedEntry(
                        unit_id=unit_id,
                        kind="dialogue",
                        source=source,
                        speaker=_speaker_from_prefix(prefix),
                        origin=origins[header_index],
                        target_span=(target_literal.start, target_literal.end),
                        context_prev=previous_dialogue,
                        line=index + 1,
                    )
                )
                previous_dialogue = source
                statement_number += 1
                _mark_range(consumed, starts, starts[next_index], target_literal.end)
                index = _line_index(starts, target_literal.end - 1) + 1

        for line_index in range(
            header_index + 1,
            _line_index(starts, max(block_start, block_end - 1)) + 1,
        ):
            if line_index in consumed:
                continue
            content = _line_content(text, starts, line_index)
            if not content.strip() or content.lstrip().startswith("#"):
                continue
            if '"' in content or "'" in content:
                parsed.warnings.append(
                    f"línea {line_index + 1}: estructura no reconocida; "
                    "se conserva como texto opaco"
                )

    return parsed


def serialize(parsed: ParsedFile) -> str:
    """Serializa el archivo parseado."""
    return parsed.serialize()
