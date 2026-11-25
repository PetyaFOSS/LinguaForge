"""Parser de archivos de traducción generados por el SDK."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from linguaforge.core.errors import InjectionError
from linguaforge.plugins.renpy.tl_parser import parse, serialize

GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden" / "tl_spanish"


def _strings_id(source: str) -> str:
    digest = hashlib.sha1(source.encode("utf-8")).hexdigest()[:10]
    return f"strings#{digest}"


def _dialogue(source: str, active: str = 'e ""') -> str:
    return (
        "# game/script.rpy:1\n"
        "translate spanish start_test:\n"
        "\n"
        f"    # {source}\n"
        f"    {active}\n"
    )


def test_roundtrip_and_source_escaped_quote() -> None:
    text = _dialogue(r'e "She said, \"Wait.\""')
    parsed = parse(text)
    assert serialize(parsed) == text
    assert parsed.entries[0].source == r'She said, \"Wait.\"'


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (r'e "She said, \"Wait.\""', r'She said, \"Wait.\"'),
        (r'e "A \\ backslash."', r'A \\ backslash.'),
        (r'e "Line one\nLine two."', r'Line one\nLine two.'),
        (r'e "It\'s fine."', r"It\'s fine."),
        (r'e "100%% sure."', "100%% sure."),
        (r'e "Braces {{literal}}."', "Braces {{literal}}."),
        (r'e "Brackets [[note]]."', "Brackets [[note]]."),
    ],
)
def test_escape_cases_roundtrip_and_source(source: str, expected: str) -> None:
    text = _dialogue(source)
    parsed = parse(text)
    assert serialize(parsed) == text
    assert len(parsed.entries) == 1
    assert parsed.entries[0].source == expected


def test_triple_quotes_single_line() -> None:
    text = _dialogue('e """Quoted text."""', 'e """"""')
    parsed = parse(text)
    assert serialize(parsed) == text
    assert parsed.entries[0].source == "Quoted text."


def test_triple_quotes_multiline() -> None:
    text = _dialogue('e """Line one\nLine two"""', 'e """"""')
    parsed = parse(text)
    assert serialize(parsed) == text
    assert parsed.entries[0].source == "Line one\nLine two"


def test_strings_duplicate_old_share_target() -> None:
    text = (
        "translate spanish strings:\n"
        "\n"
        "    # game/script.rpy:2\n"
        '    old "Same text."\n'
        '    new ""\n'
        "\n"
        "    # game/script.rpy:3\n"
        '    old "Same text."\n'
        '    new ""\n'
    )
    parsed = parse(text)
    assert len(parsed.entries) == 2
    assert parsed.entries[0].unit_id == parsed.entries[1].unit_id
    parsed.set_target(parsed.entries[0].unit_id, "Texto igual.")
    changed = serialize(parsed)
    assert changed.count('new "Texto igual."') == 2
    assert serialize(parse(changed)) == changed


def test_extend_narrator_and_image_attributes() -> None:
    text = (
        "# game/script.rpy:1\n"
        "translate spanish start_test:\n"
        "\n"
        '    # "Narration."\n'
        '    ""\n'
        "\n"
        '    # extend " More."\n'
        '    extend ""\n'
        "\n"
        '    # e happy "Hello."\n'
        '    e happy ""\n'
    )
    parsed = parse(text)
    assert serialize(parsed) == text
    assert [entry.speaker for entry in parsed.entries] == [None, None, "e"]
    assert [entry.source for entry in parsed.entries] == [
        "Narration.",
        " More.",
        "Hello.",
    ]


def test_multiple_statements_ids_and_context() -> None:
    text = (
        "# game/script.rpy:1\n"
        "translate spanish start_test:\n"
        "\n"
        '    # e "One."\n'
        '    e ""\n'
        '    # e "Two."\n'
        '    e ""\n'
    )
    parsed = parse(text)
    assert serialize(parsed) == text
    assert [entry.unit_id for entry in parsed.entries] == [
        "start_test#0",
        "start_test#1",
    ]
    assert parsed.entries[1].context_prev == "One."


def test_empty_comments_only_and_no_final_newline() -> None:
    assert serialize(parse("")) == ""
    comments = "# game/script.rpy:1\n# only a comment\n"
    assert serialize(parse(comments)) == comments
    no_final = _dialogue('e "Hello."').rstrip("\n")
    parsed = parse(no_final)
    assert serialize(parsed) == no_final


def test_unknown_structure_is_preserved_with_warning() -> None:
    text = (
        "translate spanish unknown:\n"
        '    weird "opaque"\n'
    )
    parsed = parse(text)
    assert serialize(parsed) == text
    assert parsed.warnings


@pytest.mark.parametrize("path", sorted(GOLDEN.glob("*.rpy")), ids=lambda p: p.name)
def test_golden_files_roundtrip(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert serialize(parse(text)) == text


def test_serialize_rejects_null_target() -> None:
    text = _dialogue('e "Hello."')
    parsed = parse(text)
    parsed.set_target(parsed.entries[0].unit_id, "\x00")
    with pytest.raises(InjectionError, match=parsed.entries[0].unit_id):
        serialize(parsed)


@pytest.mark.parametrize(
    ("text", "expected_ids", "expected_sources", "expected_speakers"),
    [
        (
            '  translate spanish strings:\n'
            '      old "Hello"\n'
            '      new "Hola"\n',
            [_strings_id("Hello")],
            ["Hello"],
            [None],
        ),
        (
            '    # game/script.rpy:1\n'
            '    translate spanish start_test:\n'
            '\n'
            '        # e "Line one"\n'
            '        e "Línea uno"\n',
            ["start_test#0"],
            ["Line one"],
            ["e"],
        ),
    ],
)
def test_indented_header_roundtrip_and_ids(
    text: str,
    expected_ids: list[str],
    expected_sources: list[str],
    expected_speakers: list[str | None],
) -> None:
    parsed = parse(text)
    assert parsed.warnings == []
    assert [entry.unit_id for entry in parsed.entries] == expected_ids
    assert [entry.source for entry in parsed.entries] == expected_sources
    assert [entry.speaker for entry in parsed.entries] == expected_speakers
    rebuilt = serialize(parsed)
    assert rebuilt == text
    assert rebuilt.encode("utf-8") == text.encode("utf-8")


@pytest.mark.parametrize(
    ("text", "expected_ids", "expected_sources", "expected_speakers"),
    [
        (
            "# game/script.rpy:1\n"
            "translate spanish start_test:\n"
            "\n"
            '    # kaid_nvl "Hello"\n'
            "    nvl clear\n"
            '    kaid_nvl "Hola"\n',
            ["start_test#0"],
            ["Hello"],
            ["kaid_nvl"],
        ),
        (
            "# game/script.rpy:1\n"
            "translate spanish start_test:\n"
            "\n"
            '    # e "Line one"\n'
            "    $ persistent.flag = True\n"
            '    e "Línea uno"\n',
            ["start_test#0"],
            ["Line one"],
            ["e"],
        ),
    ],
)
def test_intermediate_statement_between_comment_and_active(
    text: str,
    expected_ids: list[str],
    expected_sources: list[str],
    expected_speakers: list[str | None],
) -> None:
    parsed = parse(text)
    assert parsed.warnings == []
    assert [entry.unit_id for entry in parsed.entries] == expected_ids
    assert [entry.source for entry in parsed.entries] == expected_sources
    assert [entry.speaker for entry in parsed.entries] == expected_speakers
    rebuilt = serialize(parsed)
    assert rebuilt == text
    assert rebuilt.encode("utf-8") == text.encode("utf-8")


def test_indented_header_with_intermediate_statement() -> None:
    text = (
        "  # game/script.rpy:1\n"
        "  translate spanish start_test:\n"
        "\n"
        '      # e "Hello"\n'
        "      nvl clear\n"
        '      e "Hola"\n'
    )
    parsed = parse(text)
    assert parsed.warnings == []
    assert [entry.unit_id for entry in parsed.entries] == ["start_test#0"]
    assert [entry.source for entry in parsed.entries] == ["Hello"]
    assert [entry.speaker for entry in parsed.entries] == ["e"]
    rebuilt = serialize(parsed)
    assert rebuilt == text
    assert rebuilt.encode("utf-8") == text.encode("utf-8")
