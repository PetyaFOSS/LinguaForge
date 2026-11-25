"""Integración real con el SDK y el juego de solo lectura."""

from __future__ import annotations

import os
import shutil
import time
from collections import Counter
from pathlib import Path

import pytest

from linguaforge.core import placeholders as ph
from linguaforge.core.models import UnitStatus
from linguaforge.cli import main
from linguaforge.plugins.renpy.extractor import extract
from linguaforge.plugins.renpy.injector import inject
from linguaforge.plugins.renpy.sdk import run
from linguaforge.plugins.renpy.tl_parser import parse
from linguaforge.plugins.renpy.workspace import build_game_copy

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "renpy_sample_game"
GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden" / "tl_spanish"
HEADLESS = {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}


def _golden_ids() -> set[str]:
    ids: set[str] = set()
    for path in GOLDEN.glob("*.rpy"):
        for entry in parse(path.read_text(encoding="utf-8")).entries:
            ids.add(entry.unit_id)
    return ids


def _kind(token: str) -> str:
    if token in {"{{", "[[", "%%", "\\n"}:
        return "escape"
    if token.startswith("{") and token.endswith("}"):
        return "tag"
    if token.startswith("[") and token.endswith("]"):
        return "interp"
    if token.startswith("%"):
        return "printf"
    return "other"


def _stats(units) -> None:
    total = len(units)
    with_placeholder = 0
    adjacent = 0
    kinds: Counter[str] = Counter()
    tags: Counter[str] = Counter()
    interps: Counter[str] = Counter()
    for unit in units:
        masked, tokens = ph.mask(unit.source)
        if tokens:
            with_placeholder += 1
        spans = ph.token_spans(masked)
        if any(spans[i][1] == spans[i + 1][0] for i in range(len(spans) - 1)):
            adjacent += 1
        for token in tokens:
            kinds[_kind(token)] += 1
            if _kind(token) == "tag":
                tags[token[1:-1].split("=", 1)[0].strip()] += 1
            elif _kind(token) == "interp":
                interps[token[1:-1].split("!", 1)[0].strip()] += 1

    print(f"unidades: {total}")
    print(
        f"% con placeholder: {100 * with_placeholder / total:.1f}%"
        if total
        else "% con placeholder: n/a"
    )
    print(
        f"% adyacentes: {100 * adjacent / total:.1f}%"
        if total
        else "% adyacentes: n/a"
    )
    print(
        "tipos: "
        f"tag={kinds['tag']} interp={kinds['interp']} "
        f"printf={kinds['printf']} escape={kinds['escape']}"
    )
    print("top 15 etiquetas: " + ", ".join(
        f"{name}={count}" for name, count in tags.most_common(15)
    ))
    print("top 15 interpolaciones: " + ", ".join(
        f"{name}={count}" for name, count in interps.most_common(15)
    ))


@pytest.mark.sdk
def test_real_fixture_extract_inject_lint(
    tmp_path: Path,
    sdk_path: Path,
    hash_tree,
) -> None:
    game = tmp_path / "juego"
    shutil.copytree(FIXTURE, game)
    fixture_before = hash_tree(FIXTURE / "game")
    copy_before = {
        name: digest
        for name, digest in hash_tree(game / "game").items()
        if not name.startswith("tl/")
    }

    workspace = tmp_path / "work"
    result = extract(game, workspace, {"sdk": sdk_path})
    assert {unit.id for unit in result.units} == _golden_ids()
    assert all(unit.status is UnitStatus.PENDING for unit in result.units)

    for unit in result.units:
        unit.target = "[ES] " + unit.source
        unit.status = UnitStatus.REVIEWED

    report = inject(
        game,
        result.units,
        workspace,
        {"set_default_language": True},
    )
    assert (game / "game" / "tl" / "spanish").is_dir()
    assert (game / "game" / "tl" / "spanish" / "zz_linguaforge_lang.rpy").is_file()
    assert report.written_files

    copy_after = {
        name: digest
        for name, digest in hash_tree(game / "game").items()
        if not name.startswith("tl/")
    }
    assert copy_after == copy_before
    assert hash_tree(FIXTURE / "game") == fixture_before

    completed = run(sdk_path, game, ["lint"], timeout=300, env_extra=HEADLESS)
    assert completed.returncode == 0


@pytest.mark.sdk
def test_real_fixture_cli_flow(
    tmp_path: Path,
    sdk_path: Path,
) -> None:
    game = tmp_path / "cli_game"
    shutil.copytree(FIXTURE, game)
    project = tmp_path / "cli_proyecto"

    assert main(["init", str(game), "--project", str(project)]) == 0
    assert main([
        "extract", "--project", str(project), "--sdk", str(sdk_path)
    ]) == 0
    assert main([
        "translate",
        "--project",
        str(project),
        "--chain",
        "glossary,tm,manual",
    ]) == 0
    assert main(["inject", "--project", str(project)]) == 0
    assert (game / "game" / "tl" / "spanish").is_dir()

    completed = run(sdk_path, game, ["lint"], timeout=300, env_extra=HEADLESS)
    assert completed.returncode == 0


@pytest.mark.sdk
def test_real_game_is_read_only(
    tmp_path: Path,
    sdk_path: Path,
    hash_tree,
) -> None:
    configured = os.environ.get("LINGUAFORGE_TEST_GAME", "").strip()
    if not configured or not Path(configured).is_dir():
        pytest.skip("sdk: LINGUAFORGE_TEST_GAME no está definida")

    real = Path(configured)
    before = hash_tree(real)
    tl_path = real / "game" / "tl"
    tl_before = hash_tree(tl_path)
    started = time.perf_counter()
    workspace = tmp_path / "work"
    result = extract(
        real,
        workspace,
        {"sdk": sdk_path, "copy_mode": "scripts", "timeout": 900},
    )
    elapsed = time.perf_counter() - started
    print(f"tiempo extract: {elapsed:.2f}s")
    _stats(result.units)

    copy_root = tmp_path / "copia"
    build_game_copy(real, copy_root, mode="scripts")
    for unit in result.units:
        unit.target = "[ES] " + unit.source
        unit.status = UnitStatus.REVIEWED
    if result.units:
        inject(copy_root, result.units, workspace, {"overwrite": True})

    after = hash_tree(real)
    tl_after = hash_tree(tl_path)
    assert after == before
    assert tl_after == tl_before
