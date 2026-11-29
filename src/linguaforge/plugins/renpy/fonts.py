"""Cobertura de glifos de fuentes, sin dependencias externas.

Solo lee la tabla ``cmap`` de archivos OpenType/TrueType (incluidos TTC) para
saber qué puntos de código tienen glifo. No modifica ni sustituye fuentes.
"""

from __future__ import annotations

import struct

SPANISH_CHARS = "áéíóúüñ¿¡ÁÉÍÓÚÜÑ"

_SFNT_TAGS = {
    b"\x00\x01\x00\x00",
    b"OTTO",
    b"true",
    b"typ1",
}


def _u16(data: bytes, offset: int) -> int:
    return struct.unpack_from(">H", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def _faces(data: bytes) -> list[int]:
    """Desplazamientos de las caras de un TTF/OTF o de un TTC."""
    if len(data) < 12:
        return []
    tag = data[:4]
    if tag == b"ttcf":
        count = _u32(data, 8)
        offsets: list[int] = []
        for index in range(count):
            position = 12 + 4 * index
            if position + 4 > len(data):
                break
            offsets.append(_u32(data, position))
        return offsets
    if tag in _SFNT_TAGS:
        return [0]
    return []


def _tables(data: bytes, base: int) -> dict[bytes, tuple[int, int]]:
    if base + 12 > len(data):
        return {}
    count = _u16(data, base + 4)
    tables: dict[bytes, tuple[int, int]] = {}
    for index in range(count):
        record = base + 12 + 16 * index
        if record + 16 > len(data):
            break
        tag = data[record : record + 4]
        offset = _u32(data, record + 8)
        length = _u32(data, record + 12)
        tables[tag] = (offset, length)
    return tables


def _parse_format_0(data: bytes, offset: int) -> set[int] | None:
    if offset + 262 > len(data):
        return None
    codepoints: set[int] = set()
    for codepoint in range(256):
        if data[offset + 6 + codepoint] != 0:
            codepoints.add(codepoint)
    return codepoints


def _parse_format_4(data: bytes, offset: int) -> set[int] | None:
    if offset + 14 > len(data):
        return None
    length = _u16(data, offset + 2)
    end = min(len(data), offset + length)
    seg_count = _u16(data, offset + 6) // 2
    if seg_count == 0:
        return set()
    end_codes = offset + 14
    start_codes = end_codes + seg_count * 2 + 2
    deltas = start_codes + seg_count * 2
    range_offsets = deltas + seg_count * 2
    if range_offsets + seg_count * 2 > end:
        return None
    codepoints: set[int] = set()
    for index in range(seg_count):
        start = _u16(data, start_codes + index * 2)
        last = _u16(data, end_codes + index * 2)
        if start > last:
            continue
        delta = _u16(data, deltas + index * 2)
        range_offset = _u16(data, range_offsets + index * 2)
        for codepoint in range(start, last + 1):
            if codepoint == 0xFFFF:
                continue
            if range_offset == 0:
                glyph = (codepoint + delta) & 0xFFFF
            else:
                glyph_position = (
                    range_offsets
                    + index * 2
                    + range_offset
                    + 2 * (codepoint - start)
                )
                if glyph_position + 2 > end:
                    continue
                glyph = _u16(data, glyph_position)
                if glyph == 0:
                    continue
                glyph = (glyph + delta) & 0xFFFF
            if glyph != 0:
                codepoints.add(codepoint)
    return codepoints


def _parse_format_6(data: bytes, offset: int) -> set[int] | None:
    if offset + 10 > len(data):
        return None
    first = _u16(data, offset + 6)
    count = _u16(data, offset + 8)
    if offset + 10 + count * 2 > len(data):
        return None
    codepoints: set[int] = set()
    for index in range(count):
        if _u16(data, offset + 10 + index * 2) != 0:
            codepoints.add(first + index)
    return codepoints


def _parse_format_12(data: bytes, offset: int) -> set[int] | None:
    if offset + 16 > len(data):
        return None
    groups = _u32(data, offset + 12)
    codepoints: set[int] = set()
    for index in range(groups):
        position = offset + 16 + index * 12
        if position + 12 > len(data):
            break
        start = _u32(data, position)
        last = _u32(data, position + 4)
        glyph = _u32(data, position + 8)
        if start > last or last > 0x10FFFF:
            continue
        for codepoint in range(start, last + 1):
            mapped = glyph + (codepoint - start)
            if mapped != 0:
                codepoints.add(codepoint)
    return codepoints


def _parse_subtable(data: bytes, offset: int) -> set[int] | None:
    if offset + 2 > len(data):
        return None
    fmt = _u16(data, offset)
    if fmt == 0:
        return _parse_format_0(data, offset)
    if fmt == 4:
        return _parse_format_4(data, offset)
    if fmt == 6:
        return _parse_format_6(data, offset)
    if fmt == 12:
        return _parse_format_12(data, offset)
    return None


def _cmap_codepoints(data: bytes, base: int) -> set[int] | None:
    tables = _tables(data, base)
    if b"cmap" not in tables:
        return None
    offset, _length = tables[b"cmap"]
    if offset + 4 > len(data):
        return None
    count = _u16(data, offset + 2)
    subtables: list[int] = []
    for index in range(count):
        record = offset + 4 + 8 * index
        if record + 8 > len(data):
            break
        platform = _u16(data, record)
        encoding = _u16(data, record + 2)
        subtable = offset + _u32(data, record + 4)
        if platform == 0 or (platform == 3 and encoding in {1, 10}):
            subtables.append(subtable)
    codepoints: set[int] = set()
    found = False
    for subtable in subtables:
        parsed = _parse_subtable(data, subtable)
        if parsed is not None:
            found = True
            codepoints.update(parsed)
    return codepoints if found else None


def font_codepoints(data: bytes) -> set[int] | None:
    """Puntos de código con glifo en la primera cara válida, o ``None``."""
    for base in _faces(data):
        parsed = _cmap_codepoints(data, base)
        if parsed is not None:
            return parsed
    return None


def missing_spanish(data: bytes) -> list[str] | None:
    """Caracteres españoles sin glifo; ``None`` si no se pudo leer la fuente."""
    codepoints = font_codepoints(data)
    if codepoints is None:
        return None
    return [char for char in SPANISH_CHARS if ord(char) not in codepoints]
