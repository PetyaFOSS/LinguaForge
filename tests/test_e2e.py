"""E2E con SDK y proveedor falsos: init → extract → translate → review → inject."""

from __future__ import annotations

import csv
from pathlib import Path

from linguaforge.cli import main
from linguaforge.core.models import UnitStatus
from linguaforge.core.project import Project

GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden" / "tl_spanish"

FAKE_PROVIDER = '''
import os

from linguaforge.core.models import ProviderResult, UnitStatus
from linguaforge.providers.base import TranslationProvider


class FakeProvider(TranslationProvider):
    id = "fake"

    def is_available(self):
        return True, ""

    def supports(self, src_lang, tgt_lang):
        return True

    def translate_batch(self, units, src_lang, tgt_lang):
        log = os.environ.get("FAKE_PROVIDER_LOG")
        results = []
        for unit in units:
            if log:
                with open(log, "a", encoding="utf-8") as handle:
                    handle.write(unit.source + "\\n")
            results.append(
                ProviderResult(
                    unit.id,
                    "[F] " + unit.source,
                    0.9,
                    final=True,
                    status=UnitStatus.MT,
                )
            )
        return results
'''


def _fake_sdk(tmp_path: Path) -> Path:
    sdk = tmp_path / "sdk"
    sdk.mkdir()
    launcher = sdk / "renpy.sh"
    launcher.write_text(
        "#!/bin/sh\n"
        'if [ "$2" = "translate" ]; then\n'
        '  rm -rf "$1/game/tl/spanish"\n'
        '  mkdir -p "$1/game/tl"\n'
        f"  cp -a '{GOLDEN}' \"$1/game/tl/spanish\"\n"
        "  exit 0\n"
        "fi\n"
        "echo \"Ren'Py 8.4.1.25072401\"\n",
        encoding="utf-8",
    )
    launcher.chmod(0o755)
    return sdk


def _fake_provider(tmp_path: Path, monkeypatch) -> Path:
    config_home = tmp_path / "config"
    plugins = config_home / "linguaforge" / "plugins"
    plugins.mkdir(parents=True)
    (plugins / "fake_provider.py").write_text(FAKE_PROVIDER, encoding="utf-8")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    monkeypatch.setenv("APPDATA", str(config_home))
    log = tmp_path / "calls.log"
    monkeypatch.setenv("FAKE_PROVIDER_LOG", str(log))
    return log


def test_e2e_cli(
    tmp_path: Path,
    sample_game: Path,
    monkeypatch,
    capsys,
    hash_tree,
) -> None:
    log = _fake_provider(tmp_path, monkeypatch)
    sdk = _fake_sdk(tmp_path)
    game = sample_game
    project_dir = tmp_path / "proyecto"
    before = hash_tree(game / "game")

    assert main(["init", str(game), "--project", str(project_dir)]) == 0
    assert main([
        "extract", "--project", str(project_dir), "--sdk", str(sdk)
    ]) == 0
    project = Project.load(project_dir)
    try:
        assert len(project.load_units()) == 334
        assert all(unit.status is UnitStatus.PENDING for unit in project.load_units())
    finally:
        project.close()

    assert main([
        "translate", "--project", str(project_dir), "--chain", "fake"
    ]) == 0
    project = Project.load(project_dir)
    try:
        units = project.load_units()
        assert all(unit.status is UnitStatus.MT for unit in units)
        assert project.tm.lookup_exact(units[0].source).quality == "machine"
    finally:
        project.close()

    capsys.readouterr()
    assert main([
        "review", "export", "--project", str(project_dir), "--format", "csv"
    ]) == 0
    csv_text = capsys.readouterr().out
    rows = list(csv.DictReader(csv_text.splitlines()))
    rows[0]["target"] = "REVISADO"
    review_file = tmp_path / "review.csv"
    with review_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    assert main([
        "review", "import", str(review_file), "--project", str(project_dir)
    ]) == 0

    project = Project.load(project_dir)
    try:
        units = project.load_units()
        assert units[0].status is UnitStatus.REVIEWED
        assert units[0].target == "REVISADO"
        assert project.tm.lookup_exact(units[0].source).quality == "human"
    finally:
        project.close()

    assert main(["inject", "--project", str(project_dir)]) == 0
    assert (game / "game" / "tl" / "spanish").is_dir()
    after = {
        name: digest
        for name, digest in hash_tree(game / "game").items()
        if not name.startswith("tl/")
    }
    assert after == before

    calls_before = len(log.read_text(encoding="utf-8").splitlines())
    assert main([
        "translate", "--project", str(project_dir), "--chain", "fake"
    ]) == 0
    calls_after = len(log.read_text(encoding="utf-8").splitlines())
    assert calls_after == calls_before
