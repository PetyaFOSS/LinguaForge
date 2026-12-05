"""CLI: subcomandos, códigos de salida, revisión y doctor."""

from __future__ import annotations

import csv
import shutil
import types
from pathlib import Path

import pytest

from linguaforge.cli import main
from linguaforge.core.errors import LinguaForgeError
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.project import Project
from linguaforge.core.translation_memory import TMEntry
from linguaforge.plugins.renpy.tl_parser import parse

GOLDEN = Path(__file__).resolve().parent / "fixtures" / "golden" / "tl_spanish"


def _project(tmp_path: Path, sample_game: Path) -> Project:
    return Project.create(tmp_path / "proj", sample_game)


def _net_plugin(tmp_path: Path, monkeypatch) -> None:
    config_home = tmp_path / "config"
    plugins = config_home / "linguaforge" / "plugins"
    plugins.mkdir(parents=True)
    (plugins / "net_provider.py").write_text(
        '''
from linguaforge.providers.base import TranslationProvider


class NetProvider(TranslationProvider):
    id = "net"
    requires_network = True

    def is_available(self):
        return True, ""

    def supports(self, src_lang, tgt_lang):
        return True

    def translate_batch(self, units, src_lang, tgt_lang):
        return []
''',
        encoding="utf-8",
    )
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config_home))
    monkeypatch.setenv("APPDATA", str(config_home))


def test_detect_and_init(tmp_path: Path, sample_game: Path, capsys) -> None:
    code = main(["detect", str(sample_game)])
    out = capsys.readouterr().out
    assert code == 0
    assert "renpy" in out
    assert "0.95" in out

    project_dir = tmp_path / "nuevo"
    assert main(["init", str(sample_game), "--project", str(project_dir)]) == 0
    for name in ("linguaforge.toml", "units.json", "tm.sqlite", "glossary.csv"):
        assert (project_dir / name).is_file()
    assert (project_dir / "workspace").is_dir()


def test_argument_and_engine_errors(tmp_path: Path) -> None:
    assert main(["detect"]) == 2
    assert main(["detect", str(tmp_path / "no-existe")]) == 4


def test_sdk_missing_is_code_3(
    tmp_path: Path,
    sample_game: Path,
    monkeypatch,
) -> None:
    project = _project(tmp_path, sample_game)
    project.close()
    monkeypatch.delenv("RENPY_SDK", raising=False)
    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.shutil.which",
        lambda name: None,
    )
    assert main(["extract", "--project", str(project.path)]) == 3


def test_offline_network_provider_is_code_5(
    tmp_path: Path,
    sample_game: Path,
    monkeypatch,
) -> None:
    _net_plugin(tmp_path, monkeypatch)
    project = _project(tmp_path, sample_game)
    project.close()
    assert main([
        "translate",
        "--project",
        str(project.path),
        "--chain",
        "net",
        "--offline",
    ]) == 5


@pytest.mark.parametrize(
    "provider_id",
    ["cloud", "ollama", "libretranslate"],
)
def test_offline_builtin_network_providers_are_code_5(
    tmp_path: Path,
    sample_game: Path,
    provider_id: str,
) -> None:
    project = _project(tmp_path, sample_game)
    project.close()
    assert main([
        "translate",
        "--project",
        str(project.path),
        "--chain",
        provider_id,
        "--offline",
    ]) == 5


def test_review_csv_and_po(
    tmp_path: Path,
    sample_game: Path,
    capsys,
) -> None:
    project = _project(tmp_path, sample_game)
    project.save_units(
        [TranslationUnit("u1", "Hello", "Viejo", UnitStatus.MT)],
        engine="test",
    )
    project.close()

    assert main([
        "review", "export", "--project", str(project.path), "--format", "csv"
    ]) == 0
    csv_text = capsys.readouterr().out
    assert csv_text.splitlines()[0] == "id,status,speaker,source,target,notes"

    csv_file = tmp_path / "review.csv"
    rows = list(csv.DictReader(csv_text.splitlines()))
    rows[0]["target"] = "Nuevo"
    with csv_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    assert main([
        "review", "import", str(csv_file), "--project", str(project.path)
    ]) == 0
    loaded = Project.load(project.path)
    try:
        assert loaded.load_units()[0].status is UnitStatus.REVIEWED
        assert loaded.tm.lookup_exact("Hello").quality == "human"
    finally:
        loaded.close()

    assert main([
        "review", "export", "--project", str(project.path), "--format", "po"
    ]) == 0
    po_text = capsys.readouterr().out
    assert 'msgctxt "u1"' in po_text
    po_file = tmp_path / "review.po"
    po_file.write_text(po_text.replace('msgstr "Nuevo"', 'msgstr "Poedit"'), encoding="utf-8")
    assert main([
        "review", "import", str(po_file), "--project", str(project.path)
    ]) == 0


def test_glossary_and_tm_commands(
    tmp_path: Path,
    sample_game: Path,
) -> None:
    project = _project(tmp_path, sample_game)
    project.close()
    glossary_out = tmp_path / "glossary_export.json"
    assert main([
        "glossary", "export", str(glossary_out), "--project", str(project.path)
    ]) == 0
    assert glossary_out.is_file()

    project = Project.load(project.path)
    project.tm.add(TMEntry("Hello", "Hola"))
    project.close()
    tm_out = tmp_path / "tm.csv"
    assert main([
        "tm", "export", str(tm_out), "--project", str(project.path)
    ]) == 0
    assert "Hello" in tm_out.read_text(encoding="utf-8")


def test_models_install_is_mocked(
    tmp_path: Path,
    monkeypatch,
    capsys,
) -> None:
    import argostranslate.package as package

    installed: list[object] = []
    downloaded: list[str] = []
    installed_calls: list[str] = []

    class Available:
        from_code = "en"
        to_code = "es"

        def download(self):
            downloaded.append("en-es")

        def install(self):
            installed_calls.append("en-es")

    monkeypatch.setattr(package, "get_installed_packages", lambda: installed)
    monkeypatch.setattr(package, "update_package_index", lambda: None)
    monkeypatch.setattr(package, "get_available_packages", lambda: [Available()])

    assert main(["models", "install", "argos", "--src", "en", "--tgt", "es"]) == 0
    assert downloaded == ["en-es"]
    assert installed_calls == ["en-es"]

    installed.append(types.SimpleNamespace(from_code="en", to_code="es"))
    assert main(["models", "install", "argos", "--src", "en", "--tgt", "es"]) == 0
    assert downloaded == ["en-es"]
    assert "ya instalado" in capsys.readouterr().out


def test_doctor_never_raises(capsys) -> None:
    assert main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "Python:" in out
    assert "SDK:" in out
    assert "Argos" in out
    assert "Apertium:" in out
    assert "motores:" in out
    assert "proveedores:" in out


def _injectable_project(tmp_path: Path, game: Path) -> Path:
    """Proyecto mínimo con tl_generated y unidades listas para inyectar."""
    project = Project.create(tmp_path / "proj", game)
    generated = project.workspace / "tl_generated" / "spanish"
    shutil.copytree(GOLDEN, generated)
    entries = parse(
        (generated / "script.rpy").read_text(encoding="utf-8")
    ).entries
    units = [
        TranslationUnit(
            id=entry.unit_id,
            source=entry.source,
            kind=entry.kind,
            status=UnitStatus.REVIEWED,
            target=f"ES {index}",
        )
        for index, entry in enumerate(entries)
    ]
    project.save_units(units, engine="renpy")
    project.close()
    return project.path


def test_inject_game_path_writes_copy_and_keeps_original(
    tmp_path: Path, sample_game: Path, hash_tree, capsys
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    copy = tmp_path / "copia"
    shutil.copytree(sample_game, copy)
    before = hash_tree(sample_game)

    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(copy),
            "--overwrite",
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "destino:" in out
    assert str(copy.resolve()) in out
    assert (copy / "game" / "tl" / "spanish" / "script.rpy").is_file()
    assert not (sample_game / "game" / "tl").exists()
    assert hash_tree(sample_game) == before


def test_inject_game_path_invalid_path_exit_2(
    tmp_path: Path, sample_game: Path, hash_tree, capsys
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    before = hash_tree(sample_game)
    bad = tmp_path / "sin_game"
    bad.mkdir()
    code = main(
        ["inject", "--project", str(project), "--game-path", str(bad)]
    )
    err = capsys.readouterr().err
    assert code == 2
    assert "game/" in err
    assert hash_tree(sample_game) == before


def test_inject_game_path_not_detected_exit_2(
    tmp_path: Path, sample_game: Path, capsys
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    bad = tmp_path / "no_juego"
    (bad / "game").mkdir(parents=True)
    (bad / "game" / "keep.txt").write_text("x", encoding="utf-8")
    code = main(
        ["inject", "--project", str(project), "--game-path", str(bad)]
    )
    err = capsys.readouterr().err
    assert code == 2
    assert "no es un juego reconocido" in err


def test_inject_game_path_same_as_original_asks_confirmation(
    tmp_path: Path, sample_game: Path, hash_tree, monkeypatch, capsys
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    before = hash_tree(sample_game)
    monkeypatch.setattr("builtins.input", lambda _prompt: "n")
    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(sample_game),
            "--overwrite",
        ]
    )
    captured = capsys.readouterr()
    assert code == 2
    assert "juego original" in captured.err
    assert "no se tocó" in captured.err
    assert not (sample_game / "game" / "tl").exists()
    assert hash_tree(sample_game) == before

    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(sample_game),
            "--overwrite",
            "--yes",
        ]
    )
    assert code == 0
    assert (sample_game / "game" / "tl" / "spanish" / "script.rpy").is_file()


def test_inject_game_path_dry_run_lists_without_writing(
    tmp_path: Path, sample_game: Path, hash_tree, capsys
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    copy = tmp_path / "copia_dry"
    shutil.copytree(sample_game, copy)
    before = hash_tree(sample_game)
    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(copy),
            "--dry-run",
        ]
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "destino:" in out
    assert "archivo:" in out
    assert "tl/spanish/script.rpy" in out
    assert not (copy / "game" / "tl").exists()
    assert hash_tree(sample_game) == before


def test_extract_respects_explicit_sdk(
    tmp_path: Path, sample_game: Path, monkeypatch
) -> None:
    project = Project.create(tmp_path / "proj_extract", sample_game)
    fake_sdk = tmp_path / "sdk"
    fake_sdk.mkdir()
    launcher = fake_sdk / "renpy.sh"
    launcher.write_text("#!/bin/sh\necho \"Ren'Py 8.5.3.1\"\n", encoding="utf-8")
    launcher.chmod(0o755)
    called: dict[str, object] = {}

    def fake_extract(project_obj, sdk=None):
        called["sdk"] = sdk
        return types.SimpleNamespace(units=[], warnings=[])

    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    code = main(
        [
            "extract",
            "--project",
            str(project.path),
            "--sdk",
            str(fake_sdk),
        ]
    )
    project.close()
    assert code == 0
    assert called["sdk"] == str(fake_sdk)


def test_extract_uses_recommended_sdk(
    tmp_path: Path, sample_game: Path, monkeypatch
) -> None:
    project = Project.create(tmp_path / "proj_recommend", sample_game)
    (sample_game / "renpy").mkdir(exist_ok=True)
    (sample_game / "renpy" / "__init__.py").write_text(
        "version_tuple = (8, 5, 3, 1)\n", encoding="utf-8"
    )
    recommended = tmp_path / "renpy-8.5.3-sdk"
    recommended.mkdir()
    launcher = recommended / "renpy.sh"
    launcher.write_text("#!/bin/sh\necho \"Ren'Py 8.5.3.1\"\n", encoding="utf-8")
    launcher.chmod(0o755)
    called: dict[str, object] = {}

    def fake_extract(project_obj, sdk=None):
        called["sdk"] = sdk
        return types.SimpleNamespace(units=[], warnings=[])

    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.discover_sdks",
        lambda _paths: [
            {
                "path": str(recommended),
                "version": "8.5.3.1",
                "version_tuple": (8, 5, 3, 1),
            }
        ],
    )
    code = main(["extract", "--project", str(project.path)])
    project.close()
    assert code == 0
    assert called["sdk"] == str(recommended)


def test_extract_game_engine_is_opt_in_and_temporary(
    tmp_path: Path, sample_game: Path, monkeypatch
) -> None:
    project = Project.create(tmp_path / "proj_engine", sample_game)
    called: dict[str, object] = {}

    def fake_materialize(game_root, destination):
        path = Path(destination)
        path.mkdir(parents=True, exist_ok=True)
        (path / "renpy.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        return path

    def fake_extract(project_obj, sdk=None):
        called["sdk"] = sdk
        called["exists"] = Path(str(sdk)).is_dir() if sdk else False
        return types.SimpleNamespace(units=[], warnings=[])

    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.materialize_game_engine_sdk",
        fake_materialize,
    )
    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    assert (
        main(
            [
                "extract",
                "--project",
                str(project.path),
                "--game-engine",
                "--sdk",
                str(tmp_path / "otro"),
            ]
        )
        == 2
    )
    code = main(
        ["extract", "--project", str(project.path), "--game-engine"]
    )
    project.close()
    assert code == 0
    assert called["exists"] is True
    assert not Path(str(called["sdk"])).exists()


def test_extract_falls_back_to_game_engine(
    tmp_path: Path, sample_game: Path, monkeypatch, capsys
) -> None:
    project = Project.create(tmp_path / "proj_fallback", sample_game)
    calls: list[object] = []

    def fake_extract(project_obj, sdk=None):
        calls.append(sdk)
        if len(calls) == 1:
            raise LinguaForgeError("box_wrap no soportado por el SDK")
        return types.SimpleNamespace(units=[], warnings=[])

    def fake_materialize(game_root, destination):
        path = Path(destination)
        path.mkdir(parents=True, exist_ok=True)
        (path / "renpy.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        return path

    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.materialize_game_engine_sdk",
        fake_materialize,
    )
    code = main(["extract", "--project", str(project.path)])
    captured = capsys.readouterr()
    project.close()
    assert code == 0
    assert "Reintentando con el motor del juego" in captured.err
    assert len(calls) == 2
    assert not Path(str(calls[1])).exists()


def test_extract_all_strategies_fail_with_code_9(
    tmp_path: Path, sample_game: Path, monkeypatch, capsys
) -> None:
    project = Project.create(tmp_path / "proj_fail", sample_game)

    def fake_extract(project_obj, sdk=None):
        raise LinguaForgeError("No module named 'synthetic'")

    def fake_materialize(game_root, destination):
        path = Path(destination)
        path.mkdir(parents=True, exist_ok=True)
        (path / "renpy.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        return path

    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.materialize_game_engine_sdk",
        fake_materialize,
    )
    code = main(["extract", "--project", str(project.path)])
    captured = capsys.readouterr()
    project.close()
    assert code == 9
    assert captured.err.count("Estrategias probadas") == 1
    assert "SDK recomendado" in captured.err
    assert "motor del juego" in captured.err


def test_harvest_adds_new_capture_strings(
    tmp_path: Path, sample_game: Path, monkeypatch, capsys
) -> None:
    project = Project.create(tmp_path / "proj_harvest", sample_game)
    project.save_units(
        [
            TranslationUnit(
                id="u1",
                source="Ya extraída",
                target="Traducida",
                kind="string",
                status=UnitStatus.MT,
            )
        ]
    )
    capture = tmp_path / "capture.json"
    capture.write_text(
        '{"schema": 1, "language": "spanish", "strings": '
        '["Ya extraída", "Traducida", "Nueva cadena", "Nueva cadena"]}',
        encoding="utf-8",
    )

    def fake_translate(project_obj, chain=None, offline=False):
        return types.SimpleNamespace(units=project_obj.load_units())

    monkeypatch.setattr("linguaforge.cli.pipeline.translate", fake_translate)
    code = main(
        [
            "harvest",
            str(project.path),
            "--from",
            str(capture),
            "--offline",
        ]
    )
    captured = capsys.readouterr()
    units = project.load_units()
    project.close()
    assert code == 0
    assert "captura leídas: 4" in captured.out
    assert "nuevas: 1" in captured.out
    assert [unit.source for unit in units].count("Nueva cadena") == 1


def test_inject_capture_flag_writes_only_in_copy(
    tmp_path: Path, sample_game: Path, hash_tree
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    copy = tmp_path / "copia_captura"
    shutil.copytree(sample_game, copy)
    before = hash_tree(sample_game)
    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(copy),
            "--overwrite",
            "--capture",
        ]
    )
    assert code == 0
    capture = copy / "game" / "zz_linguaforge_capture.rpy"
    assert capture.is_file()
    assert "translate_string" in capture.read_text(encoding="utf-8")
    assert not (sample_game / "game" / "zz_linguaforge_capture.rpy").exists()
    assert hash_tree(sample_game) == before


def test_inject_repairs_generated_files_without_recopying(
    tmp_path: Path, sample_game: Path, hash_tree
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    copy = tmp_path / "copia_reparar"
    shutil.copytree(sample_game, copy)
    tl = copy / "game" / "tl" / "spanish"
    tl.mkdir(parents=True)
    broken = tl / "zz_linguaforge_strings.rpy"
    broken.write_text('translate spanish strings:\n\n    old "sin cerrar\n', encoding="utf-8")
    keep = copy / "game" / "keep.txt"
    keep.write_text("no tocar", encoding="utf-8")
    before_original = hash_tree(sample_game)
    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(copy),
            "--overwrite",
        ]
    )
    assert code == 0
    repaired = broken.read_text(encoding="utf-8")
    assert "sin cerrar" not in repaired
    assert "translate spanish strings:" in repaired
    assert keep.read_text(encoding="utf-8") == "no tocar"
    assert hash_tree(sample_game) == before_original


def _capture_files(copy: Path) -> tuple[Path, Path, Path]:
    from linguaforge.plugins.renpy.capture import capture_script

    game = copy / "game"
    rpy = game / "zz_linguaforge_capture.rpy"
    rpyc = game / "zz_linguaforge_capture.rpyc"
    data = game / "zz_linguaforge_capture.json"
    rpy.write_text(capture_script(), encoding="utf-8")
    rpyc.write_bytes(b"compiled")
    data.write_text('{"schema": 1, "strings": []}', encoding="utf-8")
    return rpy, rpyc, data


def test_inject_without_capture_removes_previous_capture(
    tmp_path: Path, sample_game: Path, hash_tree, capsys
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    copy = tmp_path / "copia_limpiar"
    shutil.copytree(sample_game, copy)
    rpy, rpyc, data = _capture_files(copy)
    before = hash_tree(sample_game)
    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(copy),
            "--overwrite",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert "captura previa retirada (3 archivos)" in captured.out
    assert not rpy.exists()
    assert not rpyc.exists()
    assert not data.exists()
    assert hash_tree(sample_game) == before


def test_inject_keeps_capture_without_linguaforge_marker(
    tmp_path: Path, sample_game: Path, capsys
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    copy = tmp_path / "copia_ajena"
    shutil.copytree(sample_game, copy)
    game = copy / "game"
    rpy = game / "zz_linguaforge_capture.rpy"
    rpyc = game / "zz_linguaforge_capture.rpyc"
    data = game / "zz_linguaforge_capture.json"
    rpy.write_text("# archivo ajeno\n", encoding="utf-8")
    rpyc.write_bytes(b"ajeno")
    data.write_text("{}", encoding="utf-8")
    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(copy),
            "--overwrite",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert "captura previa retirada" not in captured.out
    assert rpy.is_file()
    assert rpyc.is_file()
    assert data.is_file()


def test_inject_dry_run_reports_capture_without_deleting(
    tmp_path: Path, sample_game: Path, capsys
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    copy = tmp_path / "copia_dry"
    shutil.copytree(sample_game, copy)
    rpy, rpyc, data = _capture_files(copy)
    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(copy),
            "--dry-run",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert "captura previa a retirar (3 archivos)" in captured.out
    assert rpy.is_file()
    assert rpyc.is_file()
    assert data.is_file()


def test_inject_capture_keeps_capture(
    tmp_path: Path, sample_game: Path, capsys
) -> None:
    project = _injectable_project(tmp_path, sample_game)
    copy = tmp_path / "copia_captura"
    shutil.copytree(sample_game, copy)
    rpy, rpyc, data = _capture_files(copy)
    code = main(
        [
            "inject",
            "--project",
            str(project),
            "--game-path",
            str(copy),
            "--overwrite",
            "--capture",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert rpy.is_file()
    assert rpyc.is_file()
    assert data.is_file()
    assert "captura previa retirada" not in captured.out


def test_harvest_missing_project_has_friendly_error(tmp_path: Path, capsys) -> None:
    missing = tmp_path / "no_existe"
    code = main(["harvest", str(missing)])
    captured = capsys.readouterr()
    assert code == 1
    assert f"el proyecto {missing} no existe" in captured.err
    assert "sugerencia" in captured.err
    assert "No such file or directory" not in captured.err


def test_inject_project_without_config_has_friendly_error(
    tmp_path: Path, capsys
) -> None:
    project = tmp_path / "sin_config"
    project.mkdir()
    code = main(["inject", "--project", str(project)])
    captured = capsys.readouterr()
    assert code == 1
    assert "no es un proyecto de LinguaForge" in captured.err
    assert "falta" in captured.err
    assert "No such file or directory" not in captured.err


def test_extract_falls_back_on_missing_data_file(
    tmp_path: Path, sample_game: Path, monkeypatch, capsys
) -> None:
    project = Project.create(tmp_path / "proj_data_fallback", sample_game)
    calls: list[object] = []

    def fake_extract(project_obj, sdk=None):
        calls.append(sdk)
        if len(calls) == 1:
            raise LinguaForgeError(
                "IOError: Couldn't find file 'poemwords.txt'"
            )
        return types.SimpleNamespace(units=[], warnings=[])

    def fake_materialize(game_root, destination):
        path = Path(destination)
        path.mkdir(parents=True, exist_ok=True)
        (path / "renpy.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        return path

    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.materialize_game_engine_sdk",
        fake_materialize,
    )
    code = main(["extract", "--project", str(project.path)])
    captured = capsys.readouterr()
    project.close()
    assert code == 0
    assert "Reintentando con el motor del juego" in captured.err
    assert len(calls) == 2


def test_extract_protects_fewer_translated_units(
    tmp_path: Path, sample_game: Path, monkeypatch, capsys
) -> None:
    project = Project.create(tmp_path / "proj_guard", sample_game)
    previous = [
        TranslationUnit(
            id=f"u{i}",
            source=f"S{i}",
            target=f"T{i}",
            kind="string",
            status=UnitStatus.REVIEWED,
        )
        for i in range(10)
    ]
    project.save_units(previous)

    def fake_extract(project_obj, sdk=None):
        return types.SimpleNamespace(
            units=[
                TranslationUnit(
                    id="only",
                    source="Only",
                    kind="string",
                    status=UnitStatus.PENDING,
                )
            ],
            warnings=[],
        )

    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    code = main(["extract", "--project", str(project.path), "--sdk", str(tmp_path / "sdk")])
    captured = capsys.readouterr()
    units = project.load_units()
    project.close()
    assert code == 8
    assert "muchas menos" in captured.err
    assert len(units) == 10
    assert all(unit.target is not None for unit in units)


def test_extract_auto_tolerant_after_module_failures(
    tmp_path: Path, sample_game: Path, monkeypatch, capsys
) -> None:
    project = Project.create(tmp_path / "proj_auto_tolerant", sample_game)
    calls: list[object] = []

    def fake_extract(project_obj, sdk=None):
        calls.append(sdk)
        if len(calls) <= 2:
            raise LinguaForgeError("No module named 'saga'")
        return types.SimpleNamespace(units=[], warnings=[])

    def fake_materialize(game_root, destination):
        path = Path(destination)
        path.mkdir(parents=True, exist_ok=True)
        (path / "renpy.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        return path

    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.materialize_game_engine_sdk",
        fake_materialize,
    )
    code = main(["extract", "--project", str(project.path)])
    captured = capsys.readouterr()
    project.close()
    assert code == 0
    assert "reintentando automáticamente con extracción tolerante" in captured.err
    assert len(calls) == 3


def test_extract_windows_engine_without_wine_falls_back_to_sdk(
    tmp_path: Path, sample_game: Path, monkeypatch, capsys
) -> None:
    project = Project.create(tmp_path / "proj_win_fallback", sample_game)

    def fake_materialize(game_root, destination):
        raise LinguaForgeError(
            "el motor del juego es de Windows y no hay Wine"
        )

    def fake_extract(project_obj, sdk=None):
        return types.SimpleNamespace(units=[], warnings=[])

    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.materialize_game_engine_sdk",
        fake_materialize,
    )
    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    code = main(
        ["extract", "--project", str(project.path), "--game-engine"]
    )
    captured = capsys.readouterr()
    project.close()
    assert code == 0
    assert "usando el SDK de Ren'Py" in captured.err


def test_extract_game_engine_winerror_falls_back_to_sdk(
    tmp_path: Path, sample_game: Path, monkeypatch, capsys
) -> None:
    project = Project.create(tmp_path / "proj_winerror", sample_game)
    calls: list[object] = []

    def fake_materialize(game_root, destination):
        path = Path(destination)
        path.mkdir(parents=True, exist_ok=True)
        (path / "renpy.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        return path

    def fake_extract(project_obj, sdk=None):
        calls.append(sdk)
        if len(calls) == 1:
            raise LinguaForgeError("[WinError 193] Formato EXE erróneo")
        return types.SimpleNamespace(units=[], warnings=[])

    monkeypatch.setattr(
        "linguaforge.plugins.renpy.sdk.materialize_game_engine_sdk",
        fake_materialize,
    )
    monkeypatch.setattr("linguaforge.cli.pipeline.extract", fake_extract)
    code = main(
        ["extract", "--project", str(project.path), "--game-engine"]
    )
    captured = capsys.readouterr()
    project.close()
    assert code == 0
    assert "usando el SDK de Ren'Py" in captured.err
    assert len(calls) == 2
