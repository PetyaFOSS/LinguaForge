"""Cobertura de glifos sin dependencias externas."""

from __future__ import annotations

import struct

from linguaforge.plugins.renpy.fonts import (
    SPANISH_CHARS,
    font_codepoints,
    missing_spanish,
)


def _sfnt(cmap: bytes) -> bytes:
    offset = 12 + 16
    header = struct.pack(">4sHHHH", b"\x00\x01\x00\x00", 1, 0, 0, 0)
    record = b"cmap" + struct.pack(">III", 0, offset, len(cmap))
    return header + record + cmap


def _cmap_format_4(chars: str) -> bytes:
    points = sorted({ord(char) for char in chars})
    segments = [(point, point, index + 1) for index, point in enumerate(points)]
    segments.append((0xFFFF, 0xFFFF, 0))
    seg_count = len(segments)
    end_codes = b"".join(struct.pack(">H", end) for end, _, _ in segments)
    start_codes = b"".join(struct.pack(">H", start) for start, _, _ in segments)
    deltas = b"".join(
        struct.pack(">H", (glyph - start) & 0xFFFF)
        for start, _, glyph in segments
    )
    ranges = b"\x00\x00" * seg_count
    length = 16 + 8 * seg_count
    subtable = (
        struct.pack(">HHHHHHH", 4, length, 0, seg_count * 2, 0, 0, 0)
        + end_codes
        + b"\x00\x00"
        + start_codes
        + deltas
        + ranges
    )
    cmap = struct.pack(">HH", 0, 1) + struct.pack(">HHI", 3, 1, 12) + subtable
    return _sfnt(cmap)


def _cmap_format_12(chars: str) -> bytes:
    points = sorted({ord(char) for char in chars})
    groups = [(point, point, index + 1) for index, point in enumerate(points)]
    body = b"".join(
        struct.pack(">III", start, end, glyph)
        for start, end, glyph in groups
    )
    length = 16 + len(body)
    subtable = struct.pack(">HHIII", 12, 0, length, 0, len(groups)) + body
    cmap = struct.pack(">HH", 0, 1) + struct.pack(">HHI", 3, 10, 12) + subtable
    return _sfnt(cmap)


def test_format_4_covers_all_spanish() -> None:
    assert missing_spanish(_cmap_format_4(SPANISH_CHARS)) == []
    assert font_codepoints(_cmap_format_4(SPANISH_CHARS)) is not None


def test_format_4_reports_missing_characters() -> None:
    partial = SPANISH_CHARS.replace("ñ", "").replace("¿", "")
    assert missing_spanish(_cmap_format_4(partial)) == ["ñ", "¿"]


def test_format_12_and_ttc() -> None:
    data = _cmap_format_12(SPANISH_CHARS)
    assert missing_spanish(data) == []
    ttc = (
        b"ttcf"
        + struct.pack(">III", 0x00010000, 1, 16)
        + _cmap_format_12(SPANISH_CHARS.replace("ü", ""))
    )
    assert missing_spanish(ttc) == ["ü"]


def test_invalid_font_is_unavailable() -> None:
    assert missing_spanish(b"not a font") is None
    assert missing_spanish(b"\x00\x01\x00\x00" + b"\x00" * 8) is None
