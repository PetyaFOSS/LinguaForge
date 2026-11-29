"""Respaldo de fuentes por carácter en el inyector."""

from __future__ import annotations

from pathlib import Path

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.plugins.renpy.injector import (
    font_fallback_outputs,
    inject,
)

from test_fonts import SPANISH_CHARS, _cmap_format_4


def _root(
    tmp_path: Path,
    version: str = "6.99.12",
    fallback: str = SPANISH_CHARS,
) -> Path:
    root = tmp_path / "juego"
    (root / "renpy" / "common").mkdir(parents=True)
    (root / "renpy" / "__init__.py").write_text(
        f"version_tuple = ({', '.join(version.split('.'))})\n",
        encoding="utf-8",
    )
    (root / "renpy" / "common" / "DejaVuSans.ttf").write_bytes(
        _cmap_format_4(fallback)
    )
    (root / "game").mkdir()
    return root


def _add_font(root: Path, name: str, missing: str = "") -> Path:
    path = root / "game" / "fonts" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    chars = "".join(char for char in SPANISH_CHARS if char not in missing)
    path.write_bytes(_cmap_format_4(chars))
    return path


def test_font_fallback_wraps_used_font(tmp_path: Path) -> None:
    root = _root(tmp_path)
    font = _add_font(root, "bad.ttf", "ñ¿")
    (root / "game" / "script.rpy").write_text(
        'style default:\n    font "fonts/bad.ttf"\n', encoding="utf-8"
    )
    before = font.read_bytes()

    outputs, report = font_fallback_outputs(root)

    assert list(outputs) == [Path("zz_linguaforge_fonts.rpy")]
    text = outputs[Path("zz_linguaforge_fonts.rpy")]
    assert "FontGroup" in text
    assert '"fonts/bad.ttf"' in text
    assert '"DejaVuSans.ttf"' in text
    assert "241, 241" in text  # ñ
    assert "191, 191" in text  # ¿
    assert "0x10ffff" in text
    assert "start_callbacks" in text
    assert report["wrapped"] == [
        {
            "name": "bad.ttf",
            "path": "fonts/bad.ttf",
            "missing": "ñ¿",
            "most": False,
        }
    ]
    assert font.read_bytes() == before


def test_font_fallback_uses_default_for_7x(tmp_path: Path) -> None:
    root = _root(tmp_path, version="7.5.3")
    _add_font(root, "bad.ttf", "á")
    (root / "game" / "script.rpy").write_text(
        'style default:\n    font "fonts/bad.ttf"\n', encoding="utf-8"
    )
    outputs, _report = font_fallback_outputs(root)
    text = outputs[Path("zz_linguaforge_fonts.rpy")]
    assert 'if renpy.version_tuple[0] >= 7:\n        _lf_font_0.add("fonts/bad.ttf", None, None)' in text


def test_font_fallback_skips_unused_and_disabled(tmp_path: Path) -> None:
    root = _root(tmp_path)
    _add_font(root, "unused.ttf", "ñ")
    (root / "game" / "script.rpy").write_text("label start:\n    return\n", encoding="utf-8")

    outputs, report = font_fallback_outputs(root)
    assert outputs == {}
    assert "ninguna fuente problemática" in report["message"]

    outputs, report = font_fallback_outputs(root, {"font_fallback": False})
    assert outputs == {}
    assert report["enabled"] is False


def test_font_fallback_requires_complete_fallback(tmp_path: Path) -> None:
    root = _root(tmp_path, fallback=SPANISH_CHARS.replace("á", ""))
    _add_font(root, "bad.ttf", "ñ")
    (root / "game" / "script.rpy").write_text(
        'style default:\n    font "fonts/bad.ttf"\n', encoding="utf-8"
    )
    outputs, report = font_fallback_outputs(root)
    assert outputs == {}
    assert "no se encontró una fuente de respaldo completa" in report["message"]


def test_font_fallback_legacy_inline_is_reported(tmp_path: Path) -> None:
    root = _root(tmp_path, version="7.5.3")
    _add_font(root, "bad.ttf", "ñ")
    (root / "game" / "script.rpy").write_text(
        'label start:\n    "Hola {font=fonts/bad.ttf}ñ{/font}"\n',
        encoding="utf-8",
    )
    outputs, report = font_fallback_outputs(root)
    assert outputs
    assert report["inline_legacy"] == ["bad.ttf"]
    assert "Motores < 8.3" in outputs[Path("zz_linguaforge_fonts.rpy")]


def test_font_fallback_reports_large_rewrites(tmp_path: Path) -> None:
    root = _root(tmp_path)
    _add_font(root, "bad.ttf", SPANISH_CHARS)
    (root / "game" / "script.rpy").write_text(
        'style default:\n    font "fonts/bad.ttf"\n', encoding="utf-8"
    )
    _outputs, report = font_fallback_outputs(root)
    assert report["wrapped"][0]["most"] is True


def test_inject_publishes_font_fallback(tmp_path: Path) -> None:
    root = _root(tmp_path)
    _add_font(root, "bad.ttf", "ñ")
    (root / "game" / "script.rpy").write_text(
        'style default:\n    font "fonts/bad.ttf"\n', encoding="utf-8"
    )
    workspace = tmp_path / "work"
    generated = workspace / "tl_generated" / "spanish"
    generated.mkdir(parents=True)
    (generated / "script.rpy").write_text(
        "# game/script.rpy\ntranslate spanish u1:\n\n"
        '    # "Hello"\n    "Hola"\n',
        encoding="utf-8",
    )
    units = [
        TranslationUnit(
            id="u1#0",
            source="Hello",
            target="Hola",
            kind="dialogue",
            status=UnitStatus.MT,
        )
    ]
    report = inject(root, units, workspace)
    font_file = root / "game" / "tl" / "spanish" / "zz_linguaforge_fonts.rpy"
    assert font_file.is_file()
    assert font_file in report.written_files
    assert "fonts/bad.ttf" in font_file.read_text(encoding="utf-8")


def test_font_fallback_inline_uses_name_map_from_83(tmp_path: Path) -> None:
    root = _root(tmp_path, version="8.3.2")
    _add_font(root, "bad.ttf", "ñ")
    (root / "game" / "script.rpy").write_text(
        'label start:\n    "Hola {font=fonts/bad.ttf}ñ{/font}"\n',
        encoding="utf-8",
    )
    outputs, report = font_fallback_outputs(root)
    text = outputs[Path("zz_linguaforge_fonts.rpy")]
    assert report["inline_legacy"] == []
    assert "font_name_map" in text


def test_font_fallback_ignores_previous_generated_file(tmp_path: Path) -> None:
    root = _root(tmp_path)
    _add_font(root, "unused.ttf", "ñ")
    previous = root / "game" / "tl" / "spanish" / "zz_linguaforge_fonts.rpy"
    previous.parent.mkdir(parents=True)
    previous.write_text('FontGroup().add("fonts/unused.ttf")\n', encoding="utf-8")
    (root / "game" / "script.rpy").write_text("label start:\n    return\n", encoding="utf-8")
    outputs, report = font_fallback_outputs(root)
    assert outputs == {}
    assert "ninguna fuente problemática" in report["message"]
