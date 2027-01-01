#!/usr/bin/env python3
"""Puntúa un banco ciego y calcula métricas por motor.

El CSV rellenado por el usuario debe llevar `puntaje` y `errores` separados
por `;` en el mismo orden que las columnas A/B/C. La clave solo se usa después
de validar todos los puntajes.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

CODES = ("PH", "NOM", "LIT", "GEN", "REG", "OMI", "ING", "OTR")


def _parse_scores(value: str, columns: list[str]) -> list[int]:
    if not (value or "").strip():
        raise ValueError(
            f"faltan puntajes para las {len(columns)} columnas "
            "(se esperan valores 0/1/2 separados por ';')"
        )
    parts = [part.strip() for part in re.split(r"[;|]", value or "")]
    if len(parts) != len(columns):
        raise ValueError(
            f"se esperaban {len(columns)} puntajes separados por ';', "
            f"se encontraron {len(parts)}"
        )
    scores: list[int] = []
    for part in parts:
        if part not in {"0", "1", "2"}:
            raise ValueError(f"puntaje inválido: {part!r} (solo 0, 1 o 2)")
        scores.append(int(part))
    return scores


def _parse_errors(value: str, columns: list[str]) -> list[list[str]]:
    parts = [part.strip() for part in (value or "").split(";")]
    if len(parts) < len(columns):
        parts.extend([""] * (len(columns) - len(parts)))
    result: list[list[str]] = []
    for part in parts[: len(columns)]:
        codes = [
            code.upper()
            for code in re.split(r"[,\s]+", part)
            if code.strip()
        ]
        result.append([code if code in CODES else "OTR" for code in codes] or [])
    return result


def score(csv_path: Path, key_path: Path) -> tuple[dict, dict]:
    try:
        key = json.loads(key_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"no se pudo leer la clave: {exc}") from exc
    columns = list(key.get("columns") or [])
    order = key.get("order") or {}
    if not columns or not order:
        raise ValueError("la clave no tiene columnas u orden de motores")

    try:
        with csv_path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
    except OSError as exc:
        raise ValueError(f"no se pudo leer el CSV: {exc}") from exc
    if not rows:
        raise ValueError("el CSV está vacío")

    totals: dict[str, dict] = {}
    versions_by_column = {
        column: str((key.get("engines") or {}).get(column, {}).get("version", "?"))
        for column in columns
    }
    versions_by_engine = {
        str(entry.get("id")): str(entry.get("version", "?"))
        for entry in (key.get("engines") or {}).values()
        if isinstance(entry, dict) and entry.get("id")
    }
    for row in rows:
        uid = (row.get("id") or "").strip()
        if not uid:
            raise ValueError("hay una fila sin id")
        if uid not in order:
            raise ValueError(f"la unidad {uid} no está en la clave")
        try:
            scores = _parse_scores(row.get("puntaje") or "", columns)
            error_lists = _parse_errors(row.get("errores") or "", columns)
        except ValueError as exc:
            raise ValueError(f"unidad {uid}: {exc}") from exc
        for column, value, errors in zip(columns, scores, error_lists):
            engine = str(order[uid].get(column) or "")
            if not engine:
                raise ValueError(f"la clave no tiene motor para {uid}/{column}")
            entry = totals.setdefault(
                engine,
                {
                    "n": 0,
                    "sum": 0,
                    "scores": Counter(),
                    "errors": Counter(),
                    "version": versions_by_engine.get(
                        engine, versions_by_column.get(column, "?")
                    ),
                },
            )
            entry["n"] += 1
            entry["sum"] += value
            entry["scores"][value] += 1
            for code in errors:
                entry["errors"][code] += 1

    if not totals:
        raise ValueError("no hay puntajes para calcular")
    result: dict[str, dict] = {}
    for engine, entry in sorted(totals.items()):
        number = entry["n"]
        result[engine] = {
            "n": number,
            "mean": round(entry["sum"] / number, 3),
            "percent_0": round(100 * entry["scores"][0] / number, 2),
            "percent_1": round(100 * entry["scores"][1] / number, 2),
            "percent_2": round(100 * entry["scores"][2] / number, 2),
            "count_0": entry["scores"][0],
            "count_1": entry["scores"][1],
            "count_2": entry["scores"][2],
            "errors": {
                code: entry["errors"][code]
                for code in CODES
            },
            "version": entry["version"],
        }
    report = {
        "schema": 1,
        "game": key.get("game"),
        "seed": key.get("seed"),
        "n_units": len(rows),
        "engines": result,
    }
    return report, key


def render(report: dict) -> str:
    lines = [
        f"Juego: {report.get('game')}",
        f"Unidades puntuadas: {report['n_units']}",
        "",
        "| Motor | n | media | 0 | 1 | 2 | errores |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for engine, data in report["engines"].items():
        errors = ", ".join(
            f"{code}={count}"
            for code, count in data["errors"].items()
            if count
        ) or "-"
        lines.append(
            f"| {engine} ({data['version']}) | {data['n']} | "
            f"{data['mean']:.3f} | {data['count_0']} "
            f"({data['percent_0']:.1f}%) | {data['count_1']} "
            f"({data['percent_1']:.1f}%) | {data['count_2']} "
            f"({data['percent_2']:.1f}%) | {errors} |"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Puntúa un banco ciego")
    parser.add_argument("--csv", required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        report, _key = score(Path(args.csv), Path(args.key))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
