"""Tests del banco ciego y del cálculo de puntuaciones."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import bench_blind  # noqa: E402
import bench_score  # noqa: E402


def _units(count: int = 200) -> list[dict]:
    units = []
    for index in range(count):
        marker = index % 7 == 0
        source = f"Frase sintética número {index}"
        if marker:
            source += f" [var{index}]"
        units.append(
            {
                "id": f"u{index}",
                "kind": "dialogue" if index % 3 else "string",
                "source": source,
                "origin": f"game/file{index % 5}.rpy:{index}",
                "target": None,
            }
        )
    return units


def _token_counts(units: list[dict]) -> dict[str, int]:
    return {
        str(unit["id"]): (10 if index % 3 else 80)
        for index, unit in enumerate(units)
    }


def test_sample_is_reproducible_and_stratified() -> None:
    units = _units()
    counts = _token_counts(units)
    first, meta = bench_blind._sample(units, 100, 1234, counts)
    second, _ = bench_blind._sample(units, 100, 1234, counts)
    assert [unit["id"] for unit in first] == [unit["id"] for unit in second]
    assert len(first) == 100
    assert meta["markers_selected"] >= 10
    assert {unit["kind"] for unit in first} == {"dialogue", "string"}
    assert len({bench_blind._origin_file(unit) for unit in first}) >= 5


def test_balanced_engine_orders() -> None:
    engines = ["argos", "opus_base", "opus_big"]
    orders = bench_blind._balanced_orders(engines, 100, 99)
    positions = {
        engine: [sum(1 for order in orders if order[index] == engine) for index in range(3)]
        for engine in engines
    }
    for counts in positions.values():
        assert max(counts) - min(counts) <= 1


class _FakeProvider:
    id = "fake"
    model_dir = Path("/tmp/no-model")

    def is_available(self):
        return True, ""

    def translate_batch(self, units, src_lang, tgt_lang):
        from linguaforge.core.models import ProviderResult

        return [
            ProviderResult(unit_id=unit.id, text=f"ES::{unit.id}", confidence=0.5)
            for unit in units
        ]


def test_build_csv_has_no_engine_names_and_key_is_separate(
    tmp_path: Path, monkeypatch
) -> None:
    units = _units(30)
    units_path = tmp_path / "units.json"
    units_path.write_text(
        json.dumps({"schema": 1, "units": units}), encoding="utf-8"
    )
    monkeypatch.setattr(
        bench_blind, "_provider", lambda engine, src, tgt: _FakeProvider()
    )
    args = SimpleNamespace(
        units=str(units_path),
        game="Fixture",
        engines="argos,opus_base",
        n=20,
        seed=7,
        src="en",
        tgt="es",
        output=str(tmp_path / "bench"),
    )
    assert bench_blind.build(args) == 0
    csv_path = tmp_path / "bench" / "bench_Fixture_blind.csv"
    key_path = tmp_path / "bench" / "bench_Fixture_key.json"
    text = csv_path.read_text(encoding="utf-8")
    assert csv_path.is_file() and key_path.is_file()
    assert "argos" not in text
    assert "opus_base" not in text
    header = text.splitlines()[0]
    assert header.startswith("id,tipo,origen_texto,A,B,puntaje,errores")
    key = json.loads(key_path.read_text(encoding="utf-8"))
    assert key["schema"] == 1
    assert set(key["engines"]) == {"A", "B"}
    assert len(key["order"]) == 20


def test_score_calculates_metrics(tmp_path: Path) -> None:
    key = {
        "schema": 1,
        "game": "Fixture",
        "seed": 1,
        "columns": ["A", "B"],
        "engines": {
            "A": {"id": "argos", "version": "1"},
            "B": {"id": "opus_mt", "version": "2"},
        },
        "order": {
            "u1": {"A": "argos", "B": "opus_mt"},
            "u2": {"A": "opus_mt", "B": "argos"},
        },
    }
    csv_path = tmp_path / "scores.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "tipo", "origen_texto", "A", "B", "puntaje", "errores"])
        writer.writerow(["u1", "dialogue", "x", "a", "b", "2;1", "PH;GEN"])
        writer.writerow(["u2", "string", "y", "c", "d", "2;0", "OTR;"])
    key_path = tmp_path / "key.json"
    key_path.write_text(json.dumps(key), encoding="utf-8")
    report, _ = bench_score.score(csv_path, key_path)
    assert report["engines"]["argos"]["n"] == 2
    assert report["engines"]["argos"]["mean"] == 1.0
    assert report["engines"]["argos"]["count_2"] == 1
    assert report["engines"]["argos"]["count_0"] == 1
    assert report["engines"]["argos"]["errors"]["PH"] == 1
    assert report["engines"]["opus_mt"]["mean"] == 1.5
    assert report["engines"]["opus_mt"]["errors"]["GEN"] == 1
    assert report["engines"]["opus_mt"]["errors"]["OTR"] == 1


def test_score_rejects_missing_or_invalid_scores(tmp_path: Path) -> None:
    key_path = tmp_path / "key.json"
    key_path.write_text(
        json.dumps(
            {
                "columns": ["A"],
                "engines": {"A": {"version": "1"}},
                "order": {"u1": {"A": "argos"}},
            }
        ),
        encoding="utf-8",
    )
    csv_path = tmp_path / "scores.csv"
    csv_path.write_text(
        "id,tipo,origen_texto,A,puntaje,errores\nu1,d,x,a,,\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="puntajes"):
        bench_score.score(csv_path, key_path)
    csv_path.write_text(
        "id,tipo,origen_texto,A,puntaje,errores\nu1,d,x,a,3,\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="inválido"):
        bench_score.score(csv_path, key_path)
