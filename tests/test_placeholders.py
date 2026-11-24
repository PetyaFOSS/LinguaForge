"""Aserciones exactas de la sección 9 para placeholders."""

from __future__ import annotations

import pytest

from linguaforge.core.placeholders import (
    has_stray_chars,
    mask,
    token_spans,
    unmask,
    validate,
)


def test_mask_spec_example_fusion() -> None:
    assert mask("Hello {b}[player]{/b}!") == (
        "Hello XPH0X!",
        ["{b}[player]{/b}"],
    )


def test_mask_fusion_groups() -> None:
    assert mask("{b}{i}Hi{/i}{/b}") == (
        "XPH0XHiXPH1X",
        ["{b}{i}", "{/i}{/b}"],
    )
    assert mask("[a][b]") == ("XPH0X", ["[a][b]"])
    assert mask("{b}Hi{/b} [x]") == (
        "XPH0XHiXPH1X XPH2X",
        ["{b}", "{/b}", "[x]"],
    )


def test_adjacent_escapes_fuse() -> None:
    assert mask("{{[[") == ("XPH0X", ["{{[["])
    assert mask("100%%\\n") == ("100XPH0X", ["%%\\n"])
    assert mask("{{[[%%") == ("XPH0X", ["{{[[%%"])
    assert mask("{b}\\n") == ("XPH0X", ["{b}\\n"])


def test_unmask_spec_example() -> None:
    assert (
        unmask(
            "¡Hola XPH0XXPH1XXPH2X!",
            ["{b}", "[player]", "{/b}"],
        )
        == "¡Hola {b}[player]{/b}!"
    )
    assert unmask("Hola XPH0X!", ["{b}[player]{/b}"]) == (
        "Hola {b}[player]{/b}!"
    )


def test_no_tokens() -> None:
    assert mask("No tokens here") == ("No tokens here", [])


def test_escapes_are_masked_and_restored() -> None:
    original = "{{literal}} and [[x]]"
    masked, tokens = mask(original)
    assert tokens == ["{{", "[["]
    assert masked == "XPH0Xliteral}} and XPH1Xx]]"
    assert unmask(masked, tokens) == original


@pytest.mark.parametrize(
    "raw",
    [
        "{b}",
        "{/b}",
        "{color=#f00}",
        "{w=0.5}",
        "{nw}",
        "[player]",
        "[name!t]",
        "[a.b]",
        "[a[0]]",
        "%(x)s",
        "%s",
        "%d",
        "{{",
        "[[",
        "%%",
        "\\n",
    ],
)
def test_each_placeholder_type_roundtrip(raw: str) -> None:
    original = f"pre {raw} post"
    masked, tokens = mask(original)
    assert len(tokens) == 1
    assert tokens[0] == raw
    assert masked.startswith("pre XPH0X post")
    assert unmask(masked, tokens) == original


def test_token_spans() -> None:
    assert token_spans("a XPH0X b XPH10X") == [(2, 7), (10, 16)]


def test_validate_reordered_is_true() -> None:
    masked, tokens = mask("{b}Hello [player] {/b}!")
    translated = "Hola XPH2X XPH1X XPH0X!"
    assert validate(masked, translated)
    assert validate(tokens, translated)


def test_validate_fused_token_is_true() -> None:
    masked, tokens = mask("Hello {b}[player]{/b}!")
    assert validate(masked, "Hola XPH0X!")
    assert validate(tokens, "Hola XPH0X!")


def test_validate_missing_token_is_false() -> None:
    masked, _ = mask("{b}Hello [player] {/b}!")
    assert not validate(masked, "Hola XPH0X XPH1X!")


def test_validate_duplicated_token_is_false() -> None:
    masked, _ = mask("{b}Hello [player] {/b}!")
    assert not validate(masked, "Hola XPH0X XPH0X XPH1X XPH2X!")


def test_validate_invented_token_is_false() -> None:
    masked, _ = mask("{b}Hello [player] {/b}!")
    assert not validate(masked, "Hola XPH0X XPH1X XPH2X XPH3X!")


def test_validate_altered_token_is_false() -> None:
    masked, _ = mask("{b}Hello [player] {/b}!")
    assert not validate(masked, "Hola XPH 0 X XPH1X XPH2X!")


def test_validate_empty_sets() -> None:
    assert validate("", "sin tokens")
    assert not validate("", "con XPH0X")


def test_has_stray_chars() -> None:
    assert has_stray_chars(
        "A XPH0Xbracket]] and",
        "Un XPH0Xbracket]]] y",
    )
    assert not has_stray_chars(
        "A XPH0Xbracket]] and",
        "Un XPH0Xbracket]] y",
    )
    assert not has_stray_chars(
        "Un XPH0Xbracket]]] y",
        "A XPH0Xbracket]] and",
    )
