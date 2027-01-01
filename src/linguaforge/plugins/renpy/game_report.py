"""Informe de estructura de un juego Ren'Py, estrictamente de solo lectura.

No extrae, no copia y no escribe nada dentro del juego. Solo cuenta archivos,
lee cabeceras/índices RPA y detecta señales de compatibilidad.
"""

from __future__ import annotations

import os
import re
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from linguaforge.plugins.renpy import fonts as font_tools
from linguaforge.plugins.renpy import rpa_extractor
from linguaforge.plugins.renpy.archives import find_archives
from linguaforge.plugins.renpy.sdk import (
    detect_game_engine_version,
    discover_sdks,
    get_version,
    recommend_sdk,
    version_text,
)

SCHEMA = 1
IMPORTS_NOTE = "los imports dentro de .rpyc/.rpa no son visibles aquí"
_KNOWN_TOOLS = {
    "rpatool.py",
    "rpatool",
    "unrpa.py",
    "unrpa",
    "rpa_extract.py",
}
_SCRIPT_SUFFIXES = (".rpy", ".rpyc", ".rpym", ".rpymc", ".py")
_FONT_SUFFIXES = (".ttf", ".otf", ".ttc")
_RENPY_MODULES = {
    "renpy",
    "renpy.store",
    "store",
    "pygame",
    "_renpy",
}
_IMPORT_RE = re.compile(
    r"^\s*(?:from\s+([A-Za-z_][\w.]*)\s+import|import\s+([A-Za-z_][\w.]*))"
)
_FORCE_ARCHIVES_RE = re.compile(
    r"(?im)^\s*(?:define\s+)?config\.force_archives\s*=\s*"
    r"(True|true|1|False|false|0)\s*$"
)
_DEFAULT_LANGUAGE_RE = re.compile(
    r"(?im)^\s*(?:define\s+)?config\.(?:default_language|language)\s*=\s*"
    r"['\"]([A-Za-z0-9_-]{1,16})['\"]"
)


def _relative(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _in_tl(relative: Path) -> bool:
    return "tl" in relative.parts[:-1]


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""


def _decode(data: bytes) -> str:
    return data.decode("utf-8-sig", errors="replace")


def _header_version(path: Path) -> str:
    try:
        header = rpa_extractor.read_header(path)
    except (rpa_extractor.RpaError, OSError):
        return "desconocida"
    version = header.version.upper()
    if version.startswith("RPA-3.2"):
        return "RPA-3.2"
    if version.startswith("RPA-4"):
        return "RPA-4"
    if version.startswith("ALT-"):
        return "ALT"
    if version.startswith("RPA-3"):
        return "RPA-3"
    if version.startswith("RPA-2"):
        return "RPA-2"
    if version.startswith("RPA-1"):
        return "RPA-1"
    return "RPA-personalizado"


def _entry_suffix(name: str) -> str:
    suffix = Path(name.replace("\\", "/")).suffix.lower()
    return suffix or "(sin extensión)"


def _archive_info(path: Path, root: Path) -> dict[str, Any]:
    version = _header_version(path)
    info: dict[str, Any] = {
        "path": _relative(path, root),
        "version": version,
        "entries": 0,
        "by_extension": {},
        "rpyc_without_rpy": 0,
        "error": "",
    }
    if version == "desconocida":
        return info
    try:
        index = rpa_extractor.read_index(path)
    except (rpa_extractor.RpaError, OSError) as exc:
        info["error"] = str(exc)
        return info
    names = set(index)
    normalized_names = {
        name.replace("\\", "/").lower(): name for name in names
    }
    by_extension: Counter[str] = Counter()
    without_rpy = 0
    for name in names:
        by_extension[_entry_suffix(name)] += 1
        normalized = name.replace("\\", "/").lower()
        if normalized.endswith((".rpyc", ".rpymc")):
            suffix = ".rpyc" if normalized.endswith(".rpyc") else ".rpymc"
            sibling = normalized[: -len(suffix)] + (
                ".rpy" if suffix == ".rpyc" else ".rpym"
            )
            if sibling not in normalized_names:
                without_rpy += 1
    info["entries"] = len(names)
    info["by_extension"] = dict(sorted(by_extension.items()))
    info["rpyc_without_rpy"] = without_rpy
    return info


def _candidate_roots(root: Path) -> list[Path]:
    candidates: list[Path] = []
    for candidate in (
        root / "game",
        root / "data",
        root / "launcher" / "game",
        root,
    ):
        candidates.append(candidate)
    try:
        for child in root.iterdir():
            if child.is_dir():
                candidates.append(child / "game")
            elif child.is_file() and (
                os.access(child, os.X_OK)
                or child.suffix.lower() in {".sh", ".exe"}
            ):
                candidates.append(root / child.stem)
    except OSError:
        pass
    unique: list[Path] = []
    seen: set[Path] = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            resolved = candidate
        if resolved in seen:
            continue
        seen.add(resolved)
        unique.append(candidate)
    return unique


def _loose_counts(
    directory: Path, root: Path, *, recursive: bool = True
) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    rpy: set[Path] = set()
    rpyc: set[Path] = set()
    py_files: list[str] = []
    iterator = directory.rglob("*") if recursive else directory.glob("*")
    for path in sorted(iterator):
        if not path.is_file():
            continue
        relative = path.relative_to(directory)
        if recursive and _in_tl(relative):
            continue
        name = path.name.lower()
        suffix = path.suffix.lower()
        if name.endswith("_ren.py"):
            counts["_ren.py"] += 1
            py_files.append(_relative(path, root))
        elif suffix == ".py":
            counts[".py"] += 1
            py_files.append(_relative(path, root))
        elif suffix == ".rpy":
            counts[".rpy"] += 1
            rpy.add(relative)
        elif suffix == ".rpyc":
            counts[".rpyc"] += 1
            rpyc.add(relative)
        elif suffix == ".rpym":
            counts[".rpym"] += 1
        elif suffix == ".rpymc":
            counts[".rpymc"] += 1
    without_rpy = 0
    for relative in rpyc:
        sibling = relative.with_suffix(".rpy")
        if sibling not in rpy:
            without_rpy += 1
    return {
        "rpy": counts[".rpy"],
        "rpyc": counts[".rpyc"],
        "rpym": counts[".rpym"],
        "rpymc": counts[".rpymc"],
        "ren_py": counts["_ren.py"],
        "py": counts[".py"],
        "rpyc_without_rpy": without_rpy,
        "py_files": sorted(py_files),
    }


def _scan_imports(texts: list[str]) -> dict[str, list[str]]:
    found: set[str] = set()
    for text in texts:
        for line in text.splitlines():
            match = _IMPORT_RE.match(line)
            if match is None:
                continue
            module = (match.group(1) or match.group(2) or "").strip()
            if not module or module.startswith("."):
                continue
            found.add(module.split(".", 1)[0])
    stdlib = set(getattr(sys, "stdlib_module_names", set()))
    standard = sorted(name for name in found if name in stdlib)
    renpy = sorted(
        name for name in found if name in {m.split(".", 1)[0] for m in _RENPY_MODULES}
    )
    unknown = sorted(
        name for name in found if name not in stdlib and name not in renpy
    )
    return {
        "stdlib": standard,
        "renpy": renpy,
        "unknown": unknown,
        "all": sorted(found),
    }


def _archive_texts(archives: list[Path]) -> list[str]:
    texts: list[str] = []
    for archive in archives:
        if _header_version(archive) == "desconocida":
            continue
        try:
            index = rpa_extractor.read_index(archive)
        except (rpa_extractor.RpaError, OSError):
            continue
        for name, entry in index.items():
            if name.replace("\\", "/").lower().endswith((".rpy", ".rpym")):
                try:
                    texts.append(_decode(rpa_extractor.read_entry(archive, entry)))
                except (rpa_extractor.RpaError, OSError):
                    continue
    return texts


def _translations(script_root: Path, archives: list[Path]) -> dict[str, Any]:
    loose: Counter[str] = Counter()
    tl_dir = script_root / "tl"
    if tl_dir.is_dir():
        try:
            for language in sorted(tl_dir.iterdir()):
                if language.is_dir():
                    loose[language.name] = sum(
                        1 for candidate in language.rglob("*") if candidate.is_file()
                    )
        except OSError:
            pass
    packed: Counter[str] = Counter()
    for archive in archives:
        if _header_version(archive) == "desconocida":
            continue
        try:
            index = rpa_extractor.read_index(archive)
        except (rpa_extractor.RpaError, OSError):
            continue
        for name in index:
            normalized = name.replace("\\", "/").lstrip("/")
            while normalized.startswith("./"):
                normalized = normalized[2:]
            lowered = normalized.lower()
            if lowered.startswith("assets/game/"):
                normalized = normalized[len("assets/game/") :]
            elif lowered.startswith("game/"):
                normalized = normalized[len("game/") :]
            parts = normalized.split("/")
            if len(parts) >= 3 and parts[0].lower() == "tl":
                packed[parts[1]] += 1
    combined = Counter(loose)
    combined.update(packed)
    return {
        "loose": dict(sorted(loose.items())),
        "archives": dict(sorted(packed.items())),
        "combined": dict(sorted(combined.items())),
    }


def _suspicious(script_root: Path, root: Path, texts: list[str]) -> dict[str, Any]:
    py_files: list[str] = []
    init_dirs: set[str] = set()
    python_packages = False
    for path in sorted(script_root.rglob("*")):
        if path.is_dir() and path.name == "python-packages":
            python_packages = True
            continue
        if not path.is_file():
            continue
        relative = path.relative_to(script_root)
        if "renpy" in relative.parts[:-1]:
            continue
        if path.name == "__init__.py":
            init_dirs.add(relative.parent.as_posix())
        if path.suffix.lower() == ".py" and not path.name.lower().endswith("_ren.py"):
            py_files.append(_relative(path, root))
    imports = _scan_imports(texts)
    known_tools = sorted(
        path for path in py_files if Path(path).name in _KNOWN_TOOLS
    )
    unknown_py = sorted(
        path for path in py_files if Path(path).name not in _KNOWN_TOOLS
    )
    return {
        "py_files": sorted(py_files),
        "known_tools": known_tools,
        "unknown_py": unknown_py,
        "python_packages": python_packages,
        "init_outside_renpy": sorted(init_dirs),
        "imports": imports,
        "imports_note": IMPORTS_NOTE,
        "suspicious": bool(
            unknown_py
            or python_packages
            or init_dirs
            or imports["unknown"]
        ),
    }


def _config(texts: list[str]) -> dict[str, Any]:
    force_archives = False
    default_language = None
    for text in texts:
        for match in _FORCE_ARCHIVES_RE.finditer(text):
            if match.group(1).lower() in {"true", "1"}:
                force_archives = True
        if default_language is None:
            match = _DEFAULT_LANGUAGE_RE.search(text)
            if match is not None:
                default_language = match.group(1)
    return {
        "force_archives": force_archives,
        "default_language": default_language,
    }


def _encoding(directory: Path) -> dict[str, int]:
    bom = 0
    crlf = 0
    total = 0
    for path in sorted(directory.rglob("*.rpy")):
        if not path.is_file():
            continue
        total += 1
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if raw.startswith(b"\xef\xbb\xbf"):
            bom += 1
        if b"\r\n" in raw:
            crlf += 1
    return {"rpy_total": total, "with_bom": bom, "with_crlf": crlf}


def _font_records(
    base: Path, script_root: Path | None, archives: list[Path]
) -> Iterator[tuple[str, str, bytes | None]]:
    """Fuentes sueltas y empaquetadas, una a una, sin extraerlas a disco."""
    if script_root is not None:
        for path in sorted(script_root.rglob("*")):
            if path.is_file() and path.suffix.lower() in _FONT_SUFFIXES:
                try:
                    data = path.read_bytes()
                except OSError:
                    data = None
                yield path.name, _relative(path, base), data
    for archive in archives:
        if _header_version(archive) == "desconocida":
            continue
        try:
            index = rpa_extractor.read_index(archive)
        except (rpa_extractor.RpaError, OSError):
            continue
        for name, entry in sorted(index.items()):
            normalized = name.replace("\\", "/")
            if Path(normalized).suffix.lower() not in _FONT_SUFFIXES:
                continue
            try:
                data = rpa_extractor.read_entry(archive, entry)
            except (rpa_extractor.RpaError, OSError):
                data = None
            location = _relative(archive, base) + "::" + name
            yield Path(normalized).name, location, data


def _fonts(
    base: Path, script_root: Path | None, archives: list[Path]
) -> tuple[dict[str, int], dict[str, Any]]:
    counts: Counter[str] = Counter()
    missing: list[dict[str, str]] = []
    unavailable: list[dict[str, str]] = []
    checked = 0
    for name, location, data in _font_records(base, script_root, archives):
        counts[Path(name).suffix.lower().lstrip(".")] += 1
        checked += 1
        chars = None if data is None else font_tools.missing_spanish(data)
        if chars is None:
            unavailable.append({"name": name, "location": location})
        elif chars:
            missing.append(
                {
                    "name": name,
                    "location": location,
                    "missing": "".join(chars),
                }
            )
    coverage: dict[str, Any] = {
        "chars": font_tools.SPANISH_CHARS,
        "checked": checked,
        "ok": checked - len(missing) - len(unavailable),
        "missing": missing,
        "unavailable": unavailable,
    }
    return {key: counts[key] for key in ("ttf", "otf", "ttc")}, coverage


def _support(label: str) -> str:
    return {
        "directo": "soportado",
        "rpa_con_rpy": "soportado",
        "rpa_solo_rpyc": "parcial",
        "solo_rpyc": "parcial",
        "modulos_propios_sospechosos": "no soportado",
        "desconocido": "no soportado",
    }[label]


def _verdict(
    loose: dict[str, Any],
    archives: list[dict[str, Any]],
    suspicious: dict[str, Any],
) -> dict[str, Any]:
    labels: list[tuple[str, str]] = []
    rpa_rpy = sum(
        info["by_extension"].get(".rpy", 0)
        + info["by_extension"].get(".rpym", 0)
        for info in archives
    )
    rpa_rpyc = sum(
        info["by_extension"].get(".rpyc", 0)
        + info["by_extension"].get(".rpymc", 0)
        for info in archives
    )
    if suspicious["suspicious"]:
        labels.append(
            (
                "modulos_propios_sospechosos",
                "hay código Python propio o imports desconocidos",
            )
        )
    if loose["rpyc_without_rpy"] and loose["rpy"] < 2:
        labels.append(
            (
                "solo_rpyc",
                "predominan scripts compilados sueltos sin .rpy equivalente",
            )
        )
    if rpa_rpyc and not rpa_rpy:
        labels.append(("rpa_solo_rpyc", "el .rpa solo contiene .rpyc"))
    if rpa_rpy:
        labels.append(("rpa_con_rpy", "el .rpa contiene .rpy"))
    if loose["rpy"] and (
        loose["rpy"] >= 2 or not loose["rpyc_without_rpy"]
    ):
        labels.append(("directo", "hay .rpy sueltos suficientes"))
    if not labels:
        labels.append(("desconocido", "no se encontraron scripts reconocibles"))
    primary = labels[0][0]
    if primary != "modulos_propios_sospechosos":
        for candidate, _reason in labels:
            if candidate == "modulos_propios_sospechosos":
                primary = candidate
                break
    reason = next(reason for label, reason in labels if label == primary)
    return {
        "label": primary,
        "support": _support(primary),
        "reason": reason,
        "signals": [
            {"label": label, "reason": reason, "support": _support(label)}
            for label, reason in labels
        ],
    }


def build_report(root: Path | str, sdk: str | Path | None = None) -> dict[str, Any]:
    """Construye el informe determinista sin escribir en el juego."""
    base = Path(root).expanduser()
    base_is_game = base.name == "game" and base.is_dir() and not (base / "game").is_dir()
    candidates = _candidate_roots(base)
    candidate_data: list[dict[str, Any]] = []
    chosen: Path | None = None
    chosen_loose: dict[str, Any] | None = None
    chosen_archives: list[Path] = []
    for candidate in candidates:
        recursive = (
            candidate.resolve() != base.resolve()
            or base_is_game
        )
        loose = _loose_counts(candidate, base, recursive=recursive) if candidate.is_dir() else {
            "rpy": 0,
            "rpyc": 0,
            "rpym": 0,
            "rpymc": 0,
            "ren_py": 0,
            "py": 0,
            "rpyc_without_rpy": 0,
            "py_files": [],
        }
        if candidate.is_dir():
            if recursive:
                archives = find_archives(candidate)
            else:
                archives = sorted(
                    path
                    for path in candidate.iterdir()
                    if path.is_file()
                    and (
                        path.suffix.lower() in {".rpa", ".rpi"}
                        or rpa_extractor.looks_like_archive_file(path)
                    )
                )
        else:
            archives = []
        has_scripts = bool(loose["rpy"] or loose["rpyc"] or archives)
        candidate_data.append(
            {
                "path": _relative(candidate, base),
                "exists": candidate.is_dir(),
                "has_scripts": has_scripts,
                "loose": {key: loose[key] for key in ("rpy", "rpyc", "rpym", "rpymc")},
            }
        )
        if chosen is None and has_scripts:
            chosen = candidate
            chosen_loose = loose
            chosen_archives = list(archives)
    if chosen is None:
        script_root = None
        loose = {
            "rpy": 0,
            "rpyc": 0,
            "rpym": 0,
            "rpymc": 0,
            "ren_py": 0,
            "py": 0,
            "rpyc_without_rpy": 0,
            "py_files": [],
        }
    else:
        script_root = chosen
        loose = chosen_loose or {}
    archives_paths = list(chosen_archives) if script_root is not None else []
    archive_infos = [_archive_info(path, base) for path in archives_paths]
    texts: list[str] = []
    if script_root is not None:
        for path in sorted(script_root.rglob("*.rpy")):
            relative = path.relative_to(script_root)
            if not _in_tl(relative):
                texts.append(_read_text(path))
    packed_texts = _archive_texts(archives_paths)
    texts.extend(packed_texts)
    suspicious = _suspicious(
        script_root or base, base, texts
    )
    translations = _translations(script_root or base, archives_paths)
    config = _config(texts)
    encoding = _encoding(script_root or base)
    fonts, font_coverage = _fonts(base, script_root, archives_paths)
    game_version = detect_game_engine_version(base)
    available_sdks = discover_sdks([sdk] if sdk is not None else [])
    recommendation = recommend_sdk(game_version, available_sdks)
    sdk_version: tuple[int, ...] | None = None
    if sdk is not None:
        try:
            requested_sdk = Path(sdk).expanduser()
            if requested_sdk.is_file():
                requested_sdk = requested_sdk.resolve().parent
            sdk_version = get_version(requested_sdk)
        except Exception:
            sdk_version = None
    mismatch = bool(
        game_version
        and sdk_version
        and game_version[:2] != sdk_version[:2]
    )
    verdict = _verdict(loose, archive_infos, suspicious)
    return {
        "schema": SCHEMA,
        "root": str(base.resolve()),
        "script_root": _relative(script_root, base) if script_root else None,
        "script_root_is_game": bool(
            script_root is not None
            and script_root.name == "game"
            and (
                script_root.parent == base
                or (script_root == base and base.name == "game")
            )
        ),
        "candidate_roots": sorted(
            candidate_data, key=lambda item: item["path"]
        ),
        "loose_scripts": loose,
        "archives": sorted(archive_infos, key=lambda item: item["path"]),
        "translations": translations,
        "suspicious": suspicious,
        "config": config,
        "encoding": encoding,
        "fonts": fonts,
        "font_coverage": font_coverage,
        "engine": {
            "game_version": version_text(game_version)
            if game_version is not None
            else "no incluida",
            "sdk_version": version_text(sdk_version)
            if sdk_version is not None
            else None,
            "version_mismatch": mismatch,
            "available_sdks": [
                {
                    "path": item["path"],
                    "version": item["version"],
                }
                for item in available_sdks
            ],
            "recommended_sdk": (
                {
                    "path": recommendation["path"],
                    "version": recommendation["version"],
                    "exact": recommendation["exact"],
                    "warning": recommendation["warning"],
                }
                if recommendation is not None
                else None
            ),
        },
        "verdict": verdict,
    }


def render_text(report: dict[str, Any]) -> str:
    """Tabla corta en español para terminal."""
    root = report["root"]
    script_root = report["script_root"] or "(ninguna)"
    lines = [
        f"Raíz: {root}",
        f"Carpeta de scripts: {script_root}",
        (
            "  (distinta de game/)"
            if report["script_root"] and not report["script_root_is_game"]
            else "  (game/ o raíz)"
        ),
        "",
        "| Candidata | Existe | Scripts | .rpy | .rpyc |",
        "| --- | --- | --- | --- | --- |",
    ]
    for candidate in report["candidate_roots"]:
        lines.append(
            "| {path} | {exists} | {has} | {rpy} | {rpyc} |".format(
                path=candidate["path"],
                exists=candidate["exists"],
                has=candidate["has_scripts"],
                rpy=candidate["loose"]["rpy"],
                rpyc=candidate["loose"]["rpyc"],
            )
        )
    lines.extend(
        [
            "",
            "| Scripts sueltos | .rpy | .rpyc | .rpym | .rpymc | _ren.py | .py |",
            "| --- | --- | --- | --- | --- | --- | --- |",
            "| total | {rpy} | {rpyc} | {rpym} | {rpymc} | {ren_py} | {py} |".format(
                **report["loose_scripts"]
            ),
            f"| .rpyc sin .rpy | {report['loose_scripts']['rpyc_without_rpy']} | | | | | |",
            "",
            "| Archivo empaquetado | Versión | Entradas | .rpy | .rpyc | .rpyc sin .rpy |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for archive in report["archives"]:
        by_ext = archive["by_extension"]
        lines.append(
            "| {path} | {version} | {entries} | {rpy} | {rpyc} | {without} |".format(
                path=archive["path"],
                version=archive["version"],
                entries=archive["entries"],
                rpy=by_ext.get(".rpy", 0),
                rpyc=by_ext.get(".rpyc", 0),
                without=archive["rpyc_without_rpy"],
            )
        )
    if not report["archives"]:
        lines.append("| (ninguno) | | | | | |")
    tr = report["translations"]
    lines.extend(
        [
            "",
            f"Traducciones sueltas: {tr['loose'] or 'ninguna'}",
            f"Traducciones en .rpa: {tr['archives'] or 'ninguna'}",
            f"Idiomas combinados: {tr['combined'] or 'ninguno'}",
            "",
            f"Código propio: .py={len(report['suspicious']['py_files'])}"
            f" python-packages={report['suspicious']['python_packages']}"
            f" __init__ fuera de renpy={len(report['suspicious']['init_outside_renpy'])}",
            f"Herramientas conocidas: {report['suspicious']['known_tools'] or 'ninguna'}",
            f"Nota: {report['suspicious']['imports_note']}",
            f"Imports desconocidos: {report['suspicious']['imports']['unknown'] or 'ninguno'}",
            f"config.force_archives: {report['config']['force_archives']}",
            f"Idioma por defecto: {report['config']['default_language'] or 'no consta'}",
            f"Codificación .rpy: BOM={report['encoding']['with_bom']}"
            f" CRLF={report['encoding']['with_crlf']}"
            f" total={report['encoding']['rpy_total']}",
            f"Fuentes: {report['fonts']}",
        ]
    )
    coverage = report.get("font_coverage") or {}
    if coverage:
        missing_fonts = coverage.get("missing") or []
        lines.append(
            "Fuentes que no cubren el español: "
            f"{len(missing_fonts)} de {coverage.get('checked', 0)}"
        )
        if missing_fonts:
            lines.extend(
                [
                    "",
                    "| Fuente | Ubicación | Faltan |",
                    "| --- | --- | --- |",
                ]
            )
            for item in missing_fonts:
                lines.append(
                    "| {name} | {location} | {missing} |".format(**item)
                )
        else:
            lines.append(
                "Todas las fuentes revisadas cubren: "
                + str(coverage.get("chars", ""))
            )
        unavailable = coverage.get("unavailable") or []
        if unavailable:
            lines.append(
                "Fuentes no legibles: "
                + ", ".join(item["name"] for item in unavailable)
            )
    lines.extend(
        [
            f"Motor del juego: {report['engine']['game_version']}",
        ]
    )
    if report["engine"]["sdk_version"] is not None:
        lines.append(
            f"SDK: {report['engine']['sdk_version']}"
            f" (difiere mucho: {report['engine']['version_mismatch']})"
        )
    recommendation = report["engine"]["recommended_sdk"]
    if recommendation is not None:
        lines.append(
            f"SDK recomendado: {recommendation['path']}"
            f" ({recommendation['version']})"
            + ("" if recommendation["exact"] else " - " + recommendation["warning"])
        )
    elif report["engine"]["available_sdks"]:
        lines.append("SDK recomendado: no se pudo determinar")
    verdict = report["verdict"]
    lines.extend(
        [
            "",
            f"Veredicto: {verdict['label']} ({verdict['support']})",
            f"Motivo: {verdict['reason']}",
            "Señales: "
            + ", ".join(
                f"{item['label']} ({item['support']})"
                for item in verdict["signals"]
            ),
        ]
    )
    return "\n".join(lines)
