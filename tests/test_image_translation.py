"""Traducción de imágenes: OCR, re-render y aplicación segura."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

pytest.importorskip("PIL")

from PIL import Image, ImageChops, ImageDraw, ImageFont  # noqa: E402

from linguaforge.plugins.renpy import image_translation  # noqa: E402


def _synthetic(path: Path) -> None:
    image = Image.new("RGBA", (320, 90), (45, 45, 45, 255))
    draw = ImageDraw.Draw(image)
    font_path = image_translation._find_font()
    font = ImageFont.truetype(font_path, 40) if font_path else ImageFont.load_default()
    draw.text((80, 25), "START", font=font, fill=(255, 255, 255, 255))
    image.save(path)


@pytest.mark.skipif(
    shutil.which("tesseract") is None, reason="Tesseract no instalado"
)
def test_scan_and_apply_synthetic_flat_image(tmp_path: Path) -> None:
    source = tmp_path / "start.png"
    _synthetic(source)
    entry = image_translation.scan_image(source)
    assert entry.regions
    region = entry.regions[0]
    assert "START" in region.source.upper()
    assert region.safe
    region.target = "INICIO"

    game = tmp_path / "copy"
    (game / "game").mkdir(parents=True)
    shutil.copy2(source, game / "game" / "start.png")
    entry.path = "game/start.png"

    written, skipped, errors = image_translation.apply_scan(
        game, [entry], only_safe=True
    )
    assert (written, skipped, errors) == (1, 0, [])
    assert (game / "linguaforge_backups" / "images" / "game" / "start.png").is_file()

    before = Image.open(source).convert("RGB")
    after = Image.open(game / "game" / "start.png").convert("RGB")
    assert before.size == after.size
    assert ImageChops.difference(before, after).getbbox() is not None


def test_apply_skips_multiple_regions(tmp_path: Path) -> None:
    image = tmp_path / "copy" / "game" / "labels.png"
    image.parent.mkdir(parents=True)
    Image.new("RGBA", (200, 100), (20, 20, 20, 255)).save(image)
    entry = image_translation.ImageEntry(
        path="game/labels.png",
        width=200,
        height=100,
        sha256="x",
        regions=[
            image_translation.ImageRegion(
                left=10,
                top=10,
                width=80,
                height=20,
                source="One",
                confidence=90,
                target="Uno",
                safe=True,
            ),
            image_translation.ImageRegion(
                left=10,
                top=50,
                width=80,
                height=20,
                source="Two",
                confidence=90,
                target="Dos",
                safe=True,
            ),
        ],
    )
    before = image.read_bytes()
    written, skipped, errors = image_translation.apply_scan(
        tmp_path / "copy", [entry], only_safe=True
    )
    assert written == 0
    assert skipped == 1
    assert errors == []
    assert image.read_bytes() == before


@pytest.mark.skipif(
    shutil.which("tesseract") is None, reason="Tesseract no instalado"
)
def test_scan_and_apply_image_inside_rpa(tmp_path: Path) -> None:
    from linguaforge.plugins.renpy.rpa_extractor import write_archive

    source = tmp_path / "start.png"
    _synthetic(source)
    game = tmp_path / "original" / "game"
    game.mkdir(parents=True)
    write_archive(
        game / "archive.rpa",
        {"images/start.png": source.read_bytes()},
        version="RPA-3.0",
    )

    entries = image_translation.scan_root(
        tmp_path / "original", include_rpa=True
    )
    assert len(entries) == 1
    entry = entries[0]
    assert entry.archive == "game/archive.rpa"
    assert entry.path == "game/images/start.png"
    entry.regions[0].target = "INICIO"

    copy = tmp_path / "copy"
    (copy / "game").mkdir(parents=True)
    shutil.copy2(game / "archive.rpa", copy / "game" / "archive.rpa")
    written, skipped, errors = image_translation.apply_scan(
        copy, [entry], only_safe=True
    )
    assert (written, skipped, errors) == (1, 0, [])
    assert (copy / "game" / "images" / "start.png").is_file()
    assert (
        copy / "linguaforge_backups" / "images" / "game" / "images" / "start.png"
    ).is_file()
