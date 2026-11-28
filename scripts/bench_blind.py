#!/usr/bin/env python3
"""Genera un banco de calidad a ciegas para motores en→es.

No modifica el proyecto: escribe únicamente CSV y clave en `bench/`.
Traduce directamente con cada proveedor, sin glosario ni TM.
"""

from __future__ import annotations

import argparse
import csv
import importlib.metadata
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.providers.argos_provider import ArgosProvider
from linguaforge.providers.opus_mt_provider import OpusMtProvider

MARKER_RE = re.compile(
    r"\[[^\[\]]+\]|\{[^{}]+\}|%(?:\([^)]*\))?[sd]|\{\{|\[\["
)
LENGTH_BINS = (("corta", 40), ("media", 160), ("larga", 512))


def _safe_name(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", value) or "juego"


def _load_units(path: Path) -> list[Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("units"), list):
        raise ValueError("units.json no contiene una lista 'units'")
    return data["units"]


def _tokenizer() -> Any:
    model = (
        Path.home()
        / ".local/share/linguaforge/models/opus-mt/opus-mt-en-es/source.spm"
    )
    try:
        import sentencepiece as spm

        if model.is_file():
            processor = spm.SentencePieceProcessor(model_file=str(model))
            return lambda text: len(processor.encode(text, out_type=str))
    except Exception:
        pass
    return lambda text: len(str(text).split())


def _length_bin(tokens: int) -> str:
    for name, limit in LENGTH_BINS:
        if tokens <= limit:
            return name
    return "larga"


def _origin_file(unit: Any) -> str:
    origin = str(unit.get("origin") or "sin_origen")
    return origin.split(":")[0]


def _kind(unit: Any) -> str:
    value = str(unit.get("kind") or "dialogue")
    return value if value in {"dialogue", "string"} else "otro"


def _has_marker(text: str) -> bool:
    return MARKER_RE.search(text) is not None


def _shuffle_groups(
    units: list[Any], key: Any, seed: int
) -> dict[Any, list[Any]]:
    groups: dict[Any, list[Any]] = defaultdict(list)
    for unit in units:
        groups[key(unit)].append(unit)
    rng = random.Random(seed)
    for group_key in sorted(groups, key=str):
        rng.shuffle(groups[group_key])
    return groups


def _take_round_robin(
    groups: dict[Any, list[Any]], wanted: int, excluded: set[str]
) -> list[Any]:
    chosen: list[Any] = []
    indexes = {key: 0 for key in groups}
    keys = sorted(groups, key=str)
    while len(chosen) < wanted:
        progressed = False
        for key in keys:
            while indexes[key] < len(groups[key]):
                unit = groups[key][indexes[key]]
                indexes[key] += 1
                if str(unit.get("id")) in excluded:
                    continue
                chosen.append(unit)
                excluded.add(str(unit.get("id")))
                progressed = True
                break
            if len(chosen) >= wanted:
                break
        if not progressed:
            break
    return chosen


def _sample(
    candidates: list[Any], n: int, seed: int, token_counts: dict[str, int]
) -> tuple[list[Any], dict[str, Any]]:
    marker_units = [
        unit
        for unit in candidates
        if _has_marker(str(unit.get("source") or ""))
    ]
    selected: list[Any] = []
    excluded: set[str] = set()
    warnings: list[str] = []
    marker_target = min(10, n, len(marker_units))
    if marker_units:
        marker_groups = _shuffle_groups(
            marker_units, lambda unit: (_kind(unit), _length_bin(token_counts[str(unit.get("id"))]), _origin_file(unit)), seed
        )
        selected.extend(_take_round_robin(marker_groups, marker_target, excluded))
    if len(selected) < 10:
        warnings.append(
            f"solo hay {len(marker_units)} unidades con marcadores; "
            f"se incluyeron {len(selected)}"
        )
    if len(selected) < n:
        groups = _shuffle_groups(
            candidates,
            lambda unit: (_kind(unit), _length_bin(token_counts[str(unit.get("id"))]), _origin_file(unit)),
            seed + 1,
        )
        selected.extend(
            _take_round_robin(groups, n - len(selected), excluded)
        )
    return selected[:n], {
        "warnings": warnings,
        "marker_candidates": len(marker_units),
        "markers_selected": sum(
            1 for unit in selected[:n]
            if _has_marker(str(unit.get("source") or ""))
        ),
    }


def _balanced_orders(engines: list[str], count: int, seed: int) -> list[list[str]]:
    base = list(engines)
    random.Random(seed).shuffle(base)
    return [
        base[index % len(base):] + base[: index % len(base)]
        for index in range(count)
    ]


def _provider(engine: str, src: str, tgt: str) -> Any:
    if engine == "argos":
        return ArgosProvider({}, None, src_lang=src, tgt_lang=tgt)
    if engine == "opus_base":
        return OpusMtProvider(
            {"variant": "base"}, None, src_lang=src, tgt_lang=tgt
        )
    if engine == "opus_big":
        return OpusMtProvider(
            {"variant": "big"}, None, src_lang=src, tgt_lang=tgt
        )
    raise ValueError(f"motor desconocido: {engine}")


def _engine_version(engine: str, provider: Any) -> str:
    if engine == "argos":
        try:
            return importlib.metadata.version("argostranslate")
        except Exception:
            return "desconocida"
    info = getattr(provider, "model_dir", None)
    if info is not None:
        meta = Path(info) / "model_info.json"
        if meta.is_file():
            try:
                data = json.loads(meta.read_text(encoding="utf-8"))
                return str(data.get("model") or data.get("origin") or "desconocida")
            except Exception:
                pass
    return "desconocida"


def _translate(
    provider: Any,
    units: list[Any],
    src: str,
    tgt: str,
) -> dict[str, str]:
    objects = [
        TranslationUnit(
            id=str(unit.get("id")),
            source=str(unit.get("source") or ""),
            kind=str(unit.get("kind") or "dialogue"),
            origin=unit.get("origin"),
            status=UnitStatus.PENDING,
        )
        for unit in units
    ]
    results = provider.translate_batch(objects, src, tgt)
    return {
        result.unit_id: result.text or ""
        for result in results
    }


def build(args: argparse.Namespace) -> int:
    units_path = Path(args.units).expanduser()
    if not units_path.is_file():
        print(f"error: no existe {units_path}", file=sys.stderr)
        return 2
    project = units_path.parent
    game = args.game or project.name
    token_count = _tokenizer()
    raw_units = _load_units(units_path)

    candidates: list[Any] = []
    token_counts: dict[str, int] = {}
    skipped_target = skipped_long = skipped_empty = 0
    for unit in raw_units:
        source = str(unit.get("source") or "")
        if not source.strip():
            skipped_empty += 1
            continue
        if unit.get("target") is not None:
            skipped_target += 1
            continue
        if str(unit.get("target") or "") == source:
            skipped_target += 1
            continue
        tokens = token_count(source)
        if tokens > 512:
            skipped_long += 1
            continue
        uid = str(unit.get("id"))
        token_counts[uid] = tokens
        candidates.append(unit)

    if not candidates:
        print("error: no hay unidades candidatas", file=sys.stderr)
        return 2
    sample, sample_meta = _sample(
        candidates, min(args.n, len(candidates)), args.seed, token_counts
    )
    if not sample:
        print("error: la muestra quedó vacía", file=sys.stderr)
        return 2

    requested = [item.strip() for item in args.engines.split(",") if item.strip()]
    available: list[str] = []
    providers: dict[str, Any] = {}
    versions: dict[str, str] = {}
    skipped_engines: list[str] = []
    for engine in requested:
        try:
            provider = _provider(engine, args.src, args.tgt)
            ok, reason = provider.is_available()
        except Exception as exc:
            skipped_engines.append(f"{engine}: {exc}")
            continue
        if not ok:
            skipped_engines.append(f"{engine}: {reason}")
            continue
        available.append(engine)
        providers[engine] = provider
        versions[engine] = _engine_version(engine, provider)

    if not available:
        print("error: ningún motor está disponible", file=sys.stderr)
        for item in skipped_engines:
            print(f"aviso: {item}", file=sys.stderr)
        return 2

    columns = [chr(ord("A") + index) for index in range(len(available))]
    orders = _balanced_orders(available, len(sample), args.seed + 2)
    translations = {
        engine: _translate(provider, sample, args.src, args.tgt)
        for engine, provider in providers.items()
    }

    output = Path(args.output).expanduser() if args.output else project / "bench"
    output.mkdir(parents=True, exist_ok=True)
    safe = _safe_name(game)
    csv_path = output / f"bench_{safe}_blind.csv"
    key_path = output / f"bench_{safe}_key.json"

    header = ["id", "tipo", "origen_texto", *columns, "puntaje", "errores"]
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        for unit, order in zip(sample, orders):
            uid = str(unit.get("id"))
            values = [
                translations[engine].get(uid, "")
                for engine in order
            ]
            writer.writerow(
                [
                    uid,
                    _kind(unit),
                    str(unit.get("source") or ""),
                    *values,
                    "",
                    "",
                ]
            )

    key = {
        "schema": 1,
        "game": game,
        "seed": args.seed,
        "columns": columns,
        "engines": {
            column: {
                "id": engine,
                "version": versions[engine],
            }
            for column, engine in zip(columns, available)
        },
        "order": {
            str(unit.get("id")): {
                column: engine
                for column, engine in zip(columns, order)
            }
            for unit, order in zip(sample, orders)
        },
        "big_installed": _opus_big_installed(),
    }
    key_path.write_text(
        json.dumps(key, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    kinds = Counter(_kind(unit) for unit in sample)
    print(f"juego: {game}")
    print(f"unidades_candidatas: {len(candidates)}")
    print(f"muestra: {len(sample)}")
    print(f"marcadores_incluidos: {sample_meta['markers_selected']}")
    print(f"tipos: {dict(kinds)}")
    print(f"motores: {', '.join(available)}")
    print(
        "OPUS-MT big: "
        + ("instalado" if _opus_big_installed() else "no instalado")
    )
    for item in skipped_engines:
        print(f"aviso: {item}", file=sys.stderr)
    for warning in sample_meta["warnings"]:
        print(f"aviso: {warning}", file=sys.stderr)
    print(f"csv: {csv_path}")
    print(f"clave: {key_path}")
    print(
        "nota: traducción directa con cada proveedor, sin glosario ni TM; "
        "el CSV no contiene nombres de motores."
    )
    return 0


def _opus_big_installed() -> bool:
    model = (
        Path.home()
        / ".local/share/linguaforge/models/opus-mt/opus-mt-tc-big-en-es"
        / "model.bin"
    )
    return model.is_file()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Genera un banco ciego de calidad en→es"
    )
    parser.add_argument("--units", required=True)
    parser.add_argument("--game")
    parser.add_argument("--engines", default="argos,opus_base")
    parser.add_argument("--n", type=int, default=100)
    parser.add_argument("--seed", type=int, default=20261128)
    parser.add_argument("--src", default="en")
    parser.add_argument("--tgt", default="es")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    if args.n < 1:
        print("error: --n debe ser >= 1", file=sys.stderr)
        return 2
    return build(args)


if __name__ == "__main__":
    raise SystemExit(main())
