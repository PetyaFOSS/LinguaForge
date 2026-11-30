"""Escritura y validación estática de literales Ren'Py."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from linguaforge.core.errors import InjectionError
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.plugins.renpy.injector import (
    _build_outputs,
    _validate_generated_literals,
)
from linguaforge.plugins.renpy.tl_parser import quote_renpy_literal


@pytest.mark.parametrize(
    "value",
    [
        "Hola",
        'Comillas "dobles"',
        "Barra \\ invertida",
        "Salto\nreal",
        "Tabulador\treal",
        "Retorno\rreal",
        "Control\x01oculto",
        "Unicode áéíóúñü",
        "Porcentaje 100%",
        "Llaves {b}tag{/b} y [var]",
    ],
)
def test_literal_roundtrip(value: str) -> None:
    literal = quote_renpy_literal(value, "u1")
    assert "\n" not in literal
    assert ast.literal_eval(literal) == value


def test_literal_without_control_is_byte_identical() -> None:
    assert quote_renpy_literal("Hola mundo") == '"Hola mundo"'
    assert quote_renpy_literal('Comillas "x"') == '"Comillas \\"x\\""'
    assert quote_renpy_literal("Barra \\") == '"Barra \\\\"'


def test_static_validation_accepts_well_formed_output() -> None:
    text = (
        "translate spanish strings:\n\n"
        '    old "Hola"\n'
        '    new "Hello"\n'
    )
    _validate_generated_literals(
        {Path("zz_linguaforge_strings.rpy"): text},
        {"Hola": "Hello"},
    )


def test_static_validation_rejects_broken_or_duplicate() -> None:
    broken = 'translate spanish strings:\n\n    old "sin cerrar\n    new "x"\n'
    with pytest.raises(InjectionError) as error:
        _validate_generated_literals(
            {Path("zz_linguaforge_strings.rpy"): broken}, {}
        )
    assert "línea" in str(error.value)

    duplicate = (
        'translate spanish strings:\n\n'
        '    old "A"\n    new "B"\n'
        '    old "A"\n    new "C"\n'
    )
    with pytest.raises(InjectionError) as error:
        _validate_generated_literals(
            {Path("zz_linguaforge_strings.rpy"): duplicate}, {"A": "B"}
        )
    assert "duplicado" in str(error.value)

    unpaired = 'translate spanish strings:\n\n    old "A"\n'
    with pytest.raises(InjectionError) as error:
        _validate_generated_literals(
            {Path("zz_linguaforge_strings.rpy"): unpaired}, {"A": "B"}
        )
    assert "sin new" in str(error.value)

    mismatch = (
        'translate spanish strings:\n\n'
        '    old "A"\n    new "C"\n'
    )
    with pytest.raises(InjectionError) as error:
        _validate_generated_literals(
            {Path("zz_linguaforge_strings.rpy"): mismatch}, {"A": "B"}
        )
    assert "ida y vuelta" in str(error.value)


def test_build_outputs_escapes_string_controls(tmp_path: Path) -> None:
    generated = tmp_path / "generated"
    generated.mkdir()
    (generated / "script.rpy").write_text(
        "# game/script.rpy\ntranslate spanish u1:\n\n    # \"Hello\"\n    \"Hola\"\n",
        encoding="utf-8",
    )
    units = [
        TranslationUnit(
            id="u1",
            source="Hola",
            target="Línea\ncon\ttab\ry \"comillas\" y \\\\",
            kind="string",
            status=UnitStatus.MT,
        )
    ]
    outputs = _build_outputs(generated, units, "spanish", False)
    text = outputs[Path("zz_linguaforge_strings.rpy")]
    lines = [line for line in text.splitlines() if line.lstrip().startswith(("old ", "new "))]
    assert len(lines) == 2
    assert ast.literal_eval(lines[0].split("old ", 1)[1].strip()) == "Hola"
    assert ast.literal_eval(lines[1].split("new ", 1)[1].strip()) == units[0].target


def test_build_outputs_restores_tagged_month(tmp_path: Path) -> None:
    generated = tmp_path / "generated_month"
    generated.mkdir()
    (generated / "script.rpy").write_text(
        "# game/script.rpy\ntranslate spanish u1:\n\n    # \"Hello\"\n    \"Hola\"\n",
        encoding="utf-8",
    )
    units = [
        TranslationUnit(
            id="u1",
            source="{#month}November",
            target="{#month}",
            kind="string",
            status=UnitStatus.MT,
        ),
        TranslationUnit(
            id="u2",
            source="Normal",
            target="Normal ES",
            kind="string",
            status=UnitStatus.MT,
        ),
    ]
    text = _build_outputs(generated, units, "spanish", False)[
        Path("zz_linguaforge_strings.rpy")
    ]
    assert 'new "{#month}noviembre"' in text
    assert 'new "Normal ES"' in text


def test_speaker_named_old_does_not_trigger_internal_validation() -> None:
    from linguaforge.plugins.renpy.injector import (
        _validate_dialogue_outputs,
        _validate_generated_literals,
    )

    dialogue = (
        "translate spanish scene_1:\n"
        "\n"
        '    # old "Hello"\n'
        '    old "Hola" with hpunch\n'
    )
    _validate_dialogue_outputs({Path("script5.rpy"): dialogue})
    _validate_generated_literals({Path("script5.rpy"): dialogue}, {})

    with pytest.raises(InjectionError):
        _validate_dialogue_outputs(
            {
                Path("script5.rpy"): (
                    dialogue + "\ntranslate spanish strings:\n\n"
                    '    old "X"\n    new "Y"\n'
                )
            }
        )
