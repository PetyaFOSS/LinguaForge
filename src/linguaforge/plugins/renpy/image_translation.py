"""Traducción opcional de texto incrustado en imágenes (OCR + re-render).

No se ejecuta en tiempo de juego: escanea imágenes de una copia, traduce el
texto detectado y solo reemplaza regiones con fondo plano. Las imágenes
originales nunca se modifican.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence

from linguaforge import platform as portability
from linguaforge.core.errors import LinguaForgeError
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.pipeline import ProviderChain, build_providers

SUFFIXES = {".png", ".webp", ".jpg", ".jpeg", ".bmp"}
DEFAULT_MIN_CONFIDENCE = 70
DEFAULT_FONT_CANDIDATES = (
    "DejaVuSans.ttf",
    "DejaVuSans-Bold.ttf",
    "LiberationSans-Regular.ttf",
    "NotoSans-Regular.ttf",
    "arial.ttf",
    "segoeui.ttf",
)


@dataclass(slots=True)
class ImageRegion:
    left: int
    top: int
    width: int
    height: int
    source: str
    confidence: float
    target: str | None = None
    safe: bool = False
    background: tuple[int, int, int, int] = (0, 0, 0, 0)
    text_color: tuple[int, int, int, int] = (255, 255, 255, 255)
    coverage: float = 0.0
    contrast: float = 0.0
    alpha: int = 0
    note: str | None = None


@dataclass(slots=True)
class ImageEntry:
    path: str
    width: int
    height: int
    sha256: str
    archive: str | None = None
    regions: list[ImageRegion] = field(default_factory=list)


def _require_pillow() -> Any:
    try:
        from PIL import Image
    except ImportError as exc:  # pragma: no cover - depende del entorno
        raise LinguaForgeError(
            "traducir imágenes requiere Pillow; instala el extra `images`"
        ) from exc
    return Image


def _require_tesseract() -> str:
    binary = shutil.which("tesseract")
    if binary is None:
        raise LinguaForgeError(
            "traducir imágenes requiere Tesseract; instala tesseract-ocr"
        )
    return binary


def _parse_tsv(text: str, min_confidence: float) -> list[ImageRegion]:
    lines: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for raw in text.splitlines()[1:]:
        parts = raw.split("\t")
        if len(parts) < 12 or parts[0] != "5":
            continue
        try:
            conf = float(parts[10])
            left, top, width, height = (int(parts[i]) for i in (6, 7, 8, 9))
        except ValueError:
            continue
        word = parts[11].strip()
        if not word or conf < min_confidence:
            continue
        if not any(char.isalpha() for char in word):
            continue
        key = (parts[1], parts[2], parts[3], parts[4])
        lines.setdefault(key, []).append(
            {
                "left": left,
                "top": top,
                "right": left + width,
                "bottom": top + height,
                "text": word,
                "conf": conf,
            }
        )
    regions: list[ImageRegion] = []
    for words in lines.values():
        words.sort(key=lambda item: item["left"])
        text = " ".join(item["text"] for item in words)
        if len(text) < 2:
            continue
        left = min(item["left"] for item in words)
        top = min(item["top"] for item in words)
        right = max(item["right"] for item in words)
        bottom = max(item["bottom"] for item in words)
        regions.append(
            ImageRegion(
                left=left,
                top=top,
                width=max(1, right - left),
                height=max(1, bottom - top),
                source=text,
                confidence=sum(item["conf"] for item in words) / len(words),
            )
        )
    return regions


def _pixels(image: Any) -> list[tuple[int, ...]]:
    getter = getattr(image, "get_flattened_data", None)
    if getter is not None:
        return list(getter())
    return list(image.getdata())


def _sample_background(
    image: Any, region: ImageRegion
) -> tuple[tuple[int, int, int, int], tuple[int, int, int, int], bool]:
    """Devuelve fondo, color de texto y si la región es segura de reemplazar."""
    width, height = image.size
    pad = 3
    left = max(0, region.left - pad)
    top = max(0, region.top - pad)
    right = min(width, region.left + region.width + pad)
    bottom = min(height, region.top + region.height + pad)
    crop = image.crop((left, top, right, bottom)).convert("RGBA")
    pixels = _pixels(crop)
    if not pixels:
        return (0, 0, 0, 255), (255, 255, 255, 255), False
    border: list[tuple[int, int, int, int]] = []
    for x in range(crop.width):
        border.append(pixels[x])
        border.append(pixels[(crop.height - 1) * crop.width + x])
    for y in range(1, crop.height - 1):
        border.append(pixels[y * crop.width])
        border.append(pixels[y * crop.width + crop.width - 1])
    channels = list(zip(*border))
    means = tuple(sum(channel) / len(channel) for channel in channels)
    stds = []
    for channel, mean in zip(channels, means):
        stds.append((sum((value - mean) ** 2 for value in channel) / len(channel)) ** 0.5)
    flat = max(stds[:3]) <= 15.0
    background = tuple(int(round(value)) for value in means)
    inner = image.crop(
        (
            region.left,
            region.top,
            region.left + region.width,
            region.top + region.height,
        )
    ).convert("RGBA")
    inner_pixels = _pixels(inner)
    if not inner_pixels:
        return background, (255, 255, 255, 255), False
    bg = background[:3]
    far = max(
        inner_pixels,
        key=lambda pixel: sum((pixel[i] - bg[i]) ** 2 for i in range(3)),
    )
    contrast = sum((far[i] - bg[i]) ** 2 for i in range(3)) ** 0.5
    coverage = sum(
        1
        for pixel in inner_pixels
        if sum((pixel[i] - bg[i]) ** 2 for i in range(3)) ** 0.5 >= 70
    ) / len(inner_pixels)
    region.coverage = coverage
    region.contrast = contrast
    region.alpha = background[3]
    safe = (
        flat
        and background[3] >= 220
        and contrast >= 90
        and 0.02 <= coverage <= 0.55
        and region.height >= 6
    )
    return background, (far[0], far[1], far[2], 255), safe


def scan_image(
    path: Path,
    *,
    min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    language: str = "eng",
) -> ImageEntry:
    Image = _require_pillow()
    tesseract = _require_tesseract()
    data = path.read_bytes()
    with Image.open(path) as opened:
        image = opened.convert("RGBA")
        width, height = image.size
        if width < 8 or height < 8:
            return ImageEntry(
                path=str(path),
                width=width,
                height=height,
                sha256=hashlib.sha256(data).hexdigest(),
            )
        handle = tempfile.NamedTemporaryFile(
            suffix=path.suffix or ".png", delete=False
        )
        temporary_image = Path(handle.name)
        try:
            handle.write(data)
            handle.close()
            completed = subprocess.run(
                [
                    tesseract,
                    str(temporary_image),
                    "stdout",
                    "-l",
                    language,
                    "--psm",
                    "6",
                    "tsv",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
        finally:
            try:
                temporary_image.unlink(missing_ok=True)
            except OSError:
                pass
        if completed.returncode != 0:
            return ImageEntry(
                path=str(path),
                width=width,
                height=height,
                sha256=hashlib.sha256(data).hexdigest(),
            )
        regions = _parse_tsv(completed.stdout, min_confidence)
        for region in regions:
            background, text_color, safe = _sample_background(image, region)
            region.background = background
            region.text_color = text_color
            region.safe = safe
            if not safe:
                region.note = "fondo no uniforme: revisar antes de aplicar"
    return ImageEntry(
        path=str(path),
        width=width,
        height=height,
        sha256=hashlib.sha256(data).hexdigest(),
        regions=regions,
    )


def find_images(root: Path, *, limit: int | None = None) -> list[Path]:
    game = root / "game" if (root / "game").is_dir() else root
    found = sorted(
        path
        for path in game.rglob("*")
        if path.is_file() and path.suffix.lower() in SUFFIXES
    )
    return found[:limit] if limit is not None else found


def translate_image_texts(
    project: Any,
    texts: Sequence[str],
    *,
    offline: bool = True,
) -> dict[str, str]:
    unique = sorted({text for text in texts if text.strip()})
    if not unique:
        return {}
    order = list(project.config.chain.order)
    providers, _tm = build_providers(project, order, offline=offline)
    glossary = (
        project.load_glossary() if hasattr(project, "load_glossary") else None
    )
    chain = ProviderChain(
        providers,
        order=[provider.id for provider in providers],
        fuzzy_threshold=getattr(
            project.config.chain, "fuzzy_threshold", 0.85
        ),
        glossary=glossary,
    )
    units = [
        TranslationUnit(
            id=f"image#{hashlib.sha1(text.encode('utf-8')).hexdigest()[:10]}",
            source=text,
            kind="string",
            status=UnitStatus.PENDING,
        )
        for text in unique
    ]
    translated = chain.translate(
        units,
        project.config.project.source_lang,
        project.config.project.target_lang,
    )
    return {
        unit.source: unit.target
        for unit in translated
        if unit.target and unit.target.strip()
    }


def _find_font(extra: Iterable[Path] = ()) -> str | None:
    for candidate in extra:
        if candidate.is_file():
            return str(candidate)
    for name in DEFAULT_FONT_CANDIDATES:
        path = shutil.which(name)
        if path:
            return path
    roots = [
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".local/share/fonts",
    ]
    if os.name == "nt":
        windir = os.environ.get("WINDIR", "C:\\Windows")
        roots.append(Path(windir) / "Fonts")
        local = os.environ.get("LOCALAPPDATA", "")
        if local:
            roots.append(Path(local) / "Microsoft" / "Windows" / "Fonts")
        roots.append(Path.home() / "AppData" / "Local" / "Microsoft" / "Windows" / "Fonts")
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*.ttf"):
            if path.name in DEFAULT_FONT_CANDIDATES:
                return str(path)
    return None


def _scan_archive_images(
    root: Path,
    *,
    min_confidence: float,
    language: str,
    limit: int | None,
) -> list[ImageEntry]:
    from linguaforge.plugins.renpy import rpa_extractor
    from linguaforge.plugins.renpy.archives import find_archives

    game = root / "game" if (root / "game").is_dir() else root
    entries: list[ImageEntry] = []
    with tempfile.TemporaryDirectory(prefix="linguaforge-rpa-images-") as tmp:
        temporary_root = Path(tmp)
        for archive in find_archives(game):
            try:
                index = rpa_extractor.read_index(archive)
            except (rpa_extractor.RpaError, OSError):
                continue
            normalized_keys = [
                key.replace("\\", "/").lstrip("/") for key in index
            ]
            prefix = ""
            for candidate_prefix in ("assets/game/", "game/"):
                if normalized_keys and all(
                    key.lower().startswith(candidate_prefix)
                    for key in normalized_keys
                ):
                    prefix = candidate_prefix
                    break
            for name, item in sorted(index.items()):
                normalized = name.replace("\\", "/").lstrip("/")
                if prefix and normalized.lower().startswith(prefix):
                    normalized = normalized[len(prefix) :]
                if Path(normalized).suffix.lower() not in SUFFIXES:
                    continue
                if limit is not None and len(entries) >= limit:
                    return entries
                safe = rpa_extractor.safe_relative_name(normalized)
                if safe is None:
                    continue
                destination = temporary_root / "game" / safe
                destination.parent.mkdir(parents=True, exist_ok=True)
                try:
                    destination.write_bytes(
                        rpa_extractor.read_entry(archive, item)
                    )
                except (rpa_extractor.RpaError, OSError):
                    continue
                entry = scan_image(
                    destination,
                    min_confidence=min_confidence,
                    language=language,
                )
                if not entry.regions:
                    continue
                relative = Path("game") / safe
                entry.path = relative.as_posix()
                base_root = (
                    root.parent
                    if root.name == "game" and not (root / "game").is_dir()
                    else root
                )
                try:
                    entry.archive = archive.relative_to(base_root).as_posix()
                except ValueError:
                    entry.archive = archive.as_posix()
                entries.append(entry)
    return entries


def scan_root(
    root: Path,
    *,
    min_confidence: float = DEFAULT_MIN_CONFIDENCE,
    limit: int | None = None,
    language: str = "eng",
    include_rpa: bool = False,
) -> list[ImageEntry]:
    entries: list[ImageEntry] = []
    for path in find_images(root, limit=limit):
        entry = scan_image(
            path, min_confidence=min_confidence, language=language
        )
        if entry.regions:
            entries.append(entry)
    if include_rpa:
        remaining = None if limit is None else max(0, limit - len(entries))
        if remaining != 0:
            entries.extend(
                _scan_archive_images(
                    root,
                    min_confidence=min_confidence,
                    language=language,
                    limit=remaining,
                )
            )
    return entries


def _report_path(entry_path: str, root: Path) -> str:
    """Devuelve la ruta del informe relativa a la raíz cuando sea posible."""
    path = Path(entry_path)
    if not path.is_absolute():
        relative = path.as_posix()
    else:
        try:
            relative = path.relative_to(root).as_posix()
        except ValueError:
            try:
                relative = path.relative_to(root.resolve()).as_posix()
            except ValueError:
                relative = path.as_posix()
    root_is_game = (
        root.name == "game"
        and root.is_dir()
        and not (root / "game").is_dir()
    )
    if root_is_game and not relative.startswith("game/"):
        relative = "game/" + relative
    return relative


def report_payload(entries: Sequence[ImageEntry], root: Path) -> dict[str, Any]:
    return {
        "root": str(root),
        "images_with_text": len(entries),
        "regions": sum(len(entry.regions) for entry in entries),
        "safe_regions": sum(
            1 for entry in entries for region in entry.regions if region.safe
        ),
        "images": [
            {
                **{key: value for key, value in asdict(entry).items() if key != "regions"},
                "path": _report_path(entry.path, root),
                "regions": [asdict(region) for region in entry.regions],
            }
            for entry in entries
        ],
    }


def load_report(path: Path) -> list[ImageEntry]:
    data = json.loads(path.read_text(encoding="utf-8"))
    entries: list[ImageEntry] = []
    for item in data.get("images", []):
        regions = [ImageRegion(**region) for region in item.get("regions", [])]
        entries.append(
            ImageEntry(
                path=item["path"],
                width=int(item["width"]),
                height=int(item["height"]),
                sha256=item.get("sha256", ""),
                archive=item.get("archive"),
                regions=regions,
            )
        )
    return entries


def _draw_region(draw: Any, image: Any, region: ImageRegion, font_path: str | None) -> bool:
    from PIL import ImageFont

    if not font_path:
        font_path = _find_font()
    if not region.target:
        return False
    left = max(0, region.left)
    top = max(0, region.top)
    right = min(image.width, region.left + region.width)
    bottom = min(image.height, region.top + region.height)
    pad = 2
    draw.rectangle(
        (
            max(0, left - pad),
            max(0, top - pad),
            min(image.width - 1, right + pad),
            min(image.height - 1, bottom + pad),
        ),
        fill=tuple(region.background),
    )
    text = region.target.replace("\r\n", "\n").replace("\n", " ")
    max_width = max(1, right - left)
    max_height = max(1, bottom - top)
    font = None
    for candidate_size in range(max(6, int(max_height * 1.3)), 5, -1):
        try:
            font = (
                ImageFont.truetype(font_path, candidate_size)
                if font_path
                else ImageFont.load_default()
            )
        except Exception:
            font = ImageFont.load_default()
        bbox = draw.textbbox((0, 0), text, font=font)
        if bbox[2] - bbox[0] <= max_width and bbox[3] - bbox[1] <= max_height:
            break
    if font is None:
        return False
    bbox = draw.textbbox((0, 0), text, font=font)
    if bbox[2] - bbox[0] > max_width or bbox[3] - bbox[1] > max_height:
        return False
    x = left + (max_width - (bbox[2] - bbox[0])) / 2 - bbox[0]
    y = top + (max_height - (bbox[3] - bbox[1])) / 2 - bbox[1]
    draw.text((x, y), text, font=font, fill=tuple(region.text_color))
    return True


def render_entry(
    source: Path,
    destination: Path,
    entry: ImageEntry,
    *,
    font_path: str | None = None,
) -> int:
    Image = _require_pillow()
    from PIL import ImageDraw

    if not entry.regions:
        return 0
    with Image.open(source) as opened:
        image = opened.convert("RGBA")
        draw = ImageDraw.Draw(image)
        applied = 0
        for region in entry.regions:
            if region.target and _draw_region(draw, image, region, font_path):
                applied += 1
        if not applied:
            return 0
        destination.parent.mkdir(parents=True, exist_ok=True)
        suffix = source.suffix.lower()
        if suffix == ".webp":
            image.save(destination, "WEBP", quality=95)
        elif suffix in {".jpg", ".jpeg"}:
            image.convert("RGB").save(destination, "JPEG", quality=95)
        elif suffix == ".bmp":
            image.save(destination, "BMP")
        else:
            image.save(destination, "PNG")
    return applied


def _is_applicable(entry: ImageEntry, only_safe: bool) -> bool:
    """Solo se aplica una etiqueta única, traducida y sin textos raros."""
    if len(entry.regions) != 1:
        return False
    region = entry.regions[0]
    if only_safe and not region.safe:
        return False
    target = (region.target or "").strip()
    if not target or target == region.source:
        return False
    if "\\n" in target or "\n" in target or "\r" in target:
        return False
    if not any(char.isalpha() for char in target):
        return False
    return True


def apply_scan(
    root: Path,
    entries: Sequence[ImageEntry],
    *,
    only_safe: bool = True,
    dry_run: bool = False,
    font_path: str | None = None,
) -> tuple[int, int, list[str]]:
    """Aplica las regiones escaneadas a una copia; nunca al juego original."""
    root = root.resolve()
    if (
        root.name == "game"
        and root.is_dir()
        and not (root / "game").is_dir()
    ):
        root = root.parent
    written = 0
    skipped = 0
    errors: list[str] = []
    backup_root = root / "linguaforge_backups" / "images"
    for entry in entries:
        relative = Path(entry.path)
        if relative.is_absolute() or ".." in relative.parts:
            errors.append(f"{entry.path}: ruta no segura")
            continue
        destination = (root / relative).resolve()
        if root not in destination.parents and destination != root:
            errors.append(f"{entry.path}: fuera de la carpeta del juego")
            continue
        if not _is_applicable(entry, only_safe):
            skipped += 1
            continue
        regions = list(entry.regions)
        if dry_run:
            written += len(regions)
            continue
        temporary_source: Path | None = None
        temporary: Path | None = None
        try:
            if entry.archive:
                from linguaforge.plugins.renpy import rpa_extractor

                archive_path = (root / entry.archive).resolve()
                if root not in archive_path.parents and archive_path != root:
                    raise ValueError("archivo RPA fuera de la copia")
                entry_name = relative.as_posix()
                if entry_name.startswith("game/"):
                    entry_name = entry_name[5:]
                index = rpa_extractor.read_index(archive_path)
                item = index.get(entry_name)
                if item is None:
                    for key, value in index.items():
                        normalized = key.replace("\\", "/").lstrip("/")
                        if normalized == entry_name or normalized.endswith(
                            "/" + entry_name
                        ):
                            item = value
                            break
                if item is None:
                    raise ValueError("la imagen ya no está en el RPA")
                handle = tempfile.NamedTemporaryFile(
                    suffix=Path(entry_name).suffix, delete=False
                )
                handle.write(rpa_extractor.read_entry(archive_path, item))
                handle.close()
                temporary_source = Path(handle.name)
                source = temporary_source
            else:
                source = destination
                if not source.is_file():
                    raise ValueError("la imagen no existe en la copia")
            backup = backup_root / relative
            if not backup.is_file():
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, backup)
            temporary = destination.with_name(destination.name + ".lf-tmp")
            applied = render_entry(
                source,
                temporary,
                ImageEntry(
                    path=entry.path,
                    width=entry.width,
                    height=entry.height,
                    sha256=entry.sha256,
                    archive=entry.archive,
                    regions=regions,
                ),
                font_path=font_path,
            )
            if applied:
                portability.atomic_replace(temporary, destination)
                temporary = None
                written += applied
            else:
                temporary.unlink(missing_ok=True)
                temporary = None
                skipped += 1
        except Exception as exc:
            errors.append(f"{entry.path}: {exc}")
            skipped += 1
        finally:
            if temporary is not None:
                try:
                    temporary.unlink(missing_ok=True)
                except OSError:
                    pass
            if temporary_source is not None:
                temporary_source.unlink(missing_ok=True)
    return written, skipped, errors


def _region_groups(regions: Sequence[ImageRegion]) -> list[list[ImageRegion]]:
    ordered = sorted(regions, key=lambda region: (region.top, region.left))
    groups: list[list[ImageRegion]] = []
    for region in ordered:
        placed = False
        for group in groups:
            last = group[-1]
            gap = region.top - (last.top + last.height)
            overlap = min(
                region.left + region.width, last.left + last.width
            ) - max(region.left, last.left)
            if (
                gap >= -2
                and gap <= max(region.height, last.height) * 1.4
                and overlap > min(region.width, last.width) * 0.45
            ):
                group.append(region)
                placed = True
                break
        if not placed:
            groups.append([region])
    return groups


def translate_image_entries(
    project: Any,
    entries: Sequence[ImageEntry],
    *,
    offline: bool = True,
) -> int:
    """Traduce bloques de líneas contiguas y reparte el resultado."""
    processed = 0
    unique_texts = {
        "\n".join(region.source for region in group)
        for entry in entries
        for group in _region_groups(entry.regions)
    }
    targets = translate_image_texts(project, list(unique_texts), offline=offline)
    for entry in entries:
        for group in _region_groups(entry.regions):
            source = "\n".join(region.source for region in group)
            target = targets.get(source)
            if not target:
                continue
            lines = target.splitlines() or [target]
            if len(lines) == len(group):
                for region, line in zip(group, lines):
                    region.target = line.strip() or None
                    processed += 1
            elif len(group) == 1:
                region = group[0]
                region.target = " ".join(line.strip() for line in lines if line.strip())
                processed += 1
            else:
                first = group[0]
                first.left = min(region.left for region in group)
                first.top = min(region.top for region in group)
                first.width = (
                    max(region.left + region.width for region in group)
                    - first.left
                )
                first.height = (
                    max(region.top + region.height for region in group)
                    - first.top
                )
                first.target = " ".join(
                    line.strip() for line in lines if line.strip()
                )
                for region in group[1:]:
                    region.target = None
                    region.note = (
                        (region.note + "; ") if region.note else ""
                    ) + "traducción agrupada en bloque"
                processed += 1
    return processed
