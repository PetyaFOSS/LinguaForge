"""SDK: localización, versión, ejecución y versión del motor."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from linguaforge.core.errors import LinguaForgeError, SdkNotFoundError
from linguaforge.plugins.renpy import sdk


def _make_sdk(root: Path, body: str = "echo \"Ren'Py 8.4.1.25072401\"") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    launcher = root / "renpy.sh"
    launcher.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    launcher.chmod(0o755)
    return root


def test_locate_sdk_cli_wins(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cli = _make_sdk(tmp_path / "cli")
    config = _make_sdk(tmp_path / "config")
    env = _make_sdk(tmp_path / "env")
    path_sdk = _make_sdk(tmp_path / "path")
    config_file = tmp_path / "linguaforge.toml"
    config_file.write_text(
        f'[engine.renpy]\nsdk_path = "{config}"\n',
        encoding="utf-8",
    )
    monkeypatch.setenv("RENPY_SDK", str(env))
    monkeypatch.setattr(sdk.shutil, "which", lambda name: str(path_sdk / "renpy.sh"))

    assert sdk.locate_sdk(cli_path=cli, config_path=config_file) == cli
    assert sdk.locate_sdk(config_path=config_file) == config
    assert sdk.locate_sdk() == env


def test_locate_sdk_path_and_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path_sdk = _make_sdk(tmp_path / "path")
    monkeypatch.delenv("RENPY_SDK", raising=False)
    monkeypatch.setattr(sdk.shutil, "which", lambda name: str(path_sdk / "renpy.sh"))
    assert sdk.locate_sdk() == path_sdk

    monkeypatch.setattr(sdk.shutil, "which", lambda name: None)
    with pytest.raises(SdkNotFoundError) as error:
        sdk.locate_sdk(cli_path=tmp_path / "nope")
    assert str(error.value) == sdk.SDK_NOT_FOUND_MESSAGE
    assert error.value.exit_code == 3


def test_get_version(tmp_path: Path) -> None:
    sdk_dir = _make_sdk(tmp_path / "sdk")
    assert sdk.get_version(sdk_dir) == (8, 4, 1, 25072401)


def test_run_timeout(tmp_path: Path) -> None:
    sdk_dir = _make_sdk(tmp_path / "sdk", body="sleep 2")
    with pytest.raises(LinguaForgeError, match="timeout"):
        sdk.run(sdk_dir, tmp_path, ["lint"], timeout=0.1)


def test_run_with_spaces_in_path(tmp_path: Path) -> None:
    sdk_dir = _make_sdk(tmp_path / "sdk con espacio", body='printf "%s\\n" "$@"')
    basedir = tmp_path / "juego con espacio"
    basedir.mkdir()
    completed = sdk.run(sdk_dir, basedir, ["lint"], timeout=30)
    assert str(basedir) in completed.stdout


def test_run_uses_list_and_shell_false(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sdk_dir = _make_sdk(tmp_path / "sdk")
    captured: dict[str, object] = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(command, 0, "ok", "")

    monkeypatch.setattr(sdk.subprocess, "run", fake_run)
    sdk.run(sdk_dir, tmp_path, ["translate", "spanish"], timeout=12)

    command = captured["command"]
    kwargs = captured["kwargs"]
    assert isinstance(command, list)
    assert command[0].endswith("renpy.sh")
    assert kwargs["shell"] is False
    assert kwargs["timeout"] == 12


def test_detect_game_engine_version(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    renpy_dir = game / "renpy"
    renpy_dir.mkdir(parents=True)
    (renpy_dir / "vc_version.py").write_text(
        "version = '8.5.2.26010301'\n",
        encoding="utf-8",
    )
    assert sdk.detect_game_engine_version(game) == (8, 5, 2, 26010301)
    assert sdk.detect_game_engine_version(tmp_path / "nada") is None


def _run_failure(
    tmp_path: Path, body: str
) -> LinguaForgeError:
    sdk_dir = _make_sdk(tmp_path / "sdk_fallo", body=body)
    with pytest.raises(LinguaForgeError) as error:
        sdk.run(sdk_dir, tmp_path, ["translate", "spanish"], timeout=30)
    return error.value


def test_run_error_includes_stdout_and_module_hint(tmp_path: Path) -> None:
    error = _run_failure(
        tmp_path,
        'printf \'%s\\n\' "ModuleNotFoundError: No module named \'saga\'"\n'
        'printf \'%s\\n\' "TEXTO DEL JUEGO"\n'
        "exit 1",
    )
    message = str(error)
    assert "El SDK falló con código 1." in message
    assert "No module named 'saga'" in message
    assert "módulos propios (saga)" in message
    assert "no es compatible" in message
    assert "TEXTO DEL JUEGO" not in message
    assert error.exit_code == 1


def test_run_error_includes_stderr(tmp_path: Path) -> None:
    error = _run_failure(
        tmp_path,
        'printf \'%s\\n\' "Exception: fallo de prueba" >&2\n'
        'printf \'%s\\n\' "TEXTO DEL JUEGO" >&2\n'
        "exit 1",
    )
    message = str(error)
    assert "El SDK falló con código 1." in message
    assert "Exception: fallo de prueba" in message
    assert "TEXTO DEL JUEGO" not in message
    assert "módulos propios" not in message


def test_run_error_includes_stdout_and_stderr(tmp_path: Path) -> None:
    error = _run_failure(
        tmp_path,
        'printf \'%s\\n\' "ModuleNotFoundError: No module named \'saga\'"\n'
        'printf \'%s\\n\' "Error: fallo adicional" >&2\n'
        "exit 1",
    )
    message = str(error)
    assert "No module named 'saga'" in message
    assert "Error: fallo adicional" in message
    assert "módulos propios (saga)" in message


def test_run_error_limits_filtered_lines(tmp_path: Path) -> None:
    body = "\n".join(
        f'printf \'%s\\n\' "Error linea {index}"' for index in range(30)
    )
    error = _run_failure(tmp_path, body + "\nexit 1")
    message = str(error)
    assert message.count("Error linea") == 20


def _version_sdk(root: Path, version: str, body: str = "") -> Path:
    script = (
        f'if [ "$2" = "--version" ]; then echo "Ren\'Py {version}"; exit 0; fi\n'
        + body
    )
    return _make_sdk(root, body=script)


def test_detect_version_tuple(tmp_path: Path) -> None:
    renpy_dir = tmp_path / "juego" / "renpy"
    renpy_dir.mkdir(parents=True)
    (renpy_dir / "__init__.py").write_text(
        "version_tuple = (7, 5, 3, 22090809)\n",
        encoding="utf-8",
    )
    assert sdk.detect_game_engine_version(tmp_path / "juego") == (7, 5, 3)


def test_discover_and_recommend_sdks(tmp_path: Path) -> None:
    a = _version_sdk(tmp_path / "renpy-7.5.3-sdk", "7.5.3.1")
    b = _version_sdk(tmp_path / "renpy-8.0.3-sdk", "8.0.3.1")
    c = _version_sdk(tmp_path / "renpy-8.5.3-sdk", "8.5.3.1")
    sdks = sdk.discover_sdks([a, b, c])
    versions = [
        item["version"]
        for item in sdks
        if str(tmp_path) in str(item["path"])
    ]
    assert versions == ["7.5.3.1", "8.0.3.1", "8.5.3.1"]
    exact = sdk.recommend_sdk((8, 0, 3), sdks)
    assert exact is not None
    assert exact["path"] == str(b)
    assert exact["exact"] is True
    nearest = sdk.recommend_sdk((9, 1, 0), sdks)
    assert nearest is not None
    assert nearest["exact"] is False
    assert "Puede fallar" in nearest["warning"]


def test_run_parse_failure_suggests_matching_series(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    renpy_dir = game / "renpy"
    renpy_dir.mkdir(parents=True)
    (renpy_dir / "__init__.py").write_text(
        "version_tuple = (7, 5, 3, 22090809)\n",
        encoding="utf-8",
    )
    sdk_dir = _version_sdk(
        tmp_path / "sdk-8.5.3",
        "8.5.3.26051504",
        "echo 'File \"game/Phone.rpy\", line 1: box_wrap keyword argument was not given a value.'\n"
        "exit 1\n",
    )
    with pytest.raises(LinguaForgeError) as error:
        sdk.run(sdk_dir, game, ["translate", "spanish"], timeout=30)
    message = str(error.value)
    assert "Ren'Py 7.5.3" in message
    assert "8.5.3.26051504" in message
    assert "renpy-7.5.3-sdk.tar.bz2" in message
    assert "tar xjf" in message


def test_materialize_game_engine_sdk(tmp_path: Path) -> None:
    game = tmp_path / "juego"
    (game / "renpy").mkdir(parents=True)
    (game / "lib").mkdir()
    (game / "renpy" / "version.txt").write_text("x", encoding="utf-8")
    launcher = game / "Game.sh"
    launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    launcher.chmod(0o755)
    destination = tmp_path / "engine-copy"
    result = sdk.materialize_game_engine_sdk(game, destination)
    assert result == destination
    assert (destination / "renpy" / "version.txt").is_file()
    wrapper = destination / "renpy.sh"
    assert wrapper.is_file()
    assert wrapper.stat().st_mode & 0o111


def test_materialize_windows_exe_uses_wine(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    game = tmp_path / "juego"
    (game / "renpy").mkdir(parents=True)
    (game / "lib").mkdir()
    exe = game / "Game.exe"
    exe.write_bytes(b"MZ")
    monkeypatch.setattr(
        sdk.shutil,
        "which",
        lambda name: "/usr/bin/wine" if name == "wine" else None,
    )
    destination = tmp_path / "engine-copy"
    sdk.materialize_game_engine_sdk(game, destination)
    assert (destination / "Game.exe").is_file()
    wrapper = (destination / "renpy.sh").read_text(encoding="utf-8")
    assert "wine" in wrapper
    assert "Game.exe" in wrapper


def test_materialize_windows_exe_without_wine_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    game = tmp_path / "juego"
    (game / "renpy").mkdir(parents=True)
    (game / "lib").mkdir()
    (game / "Game.exe").write_bytes(b"MZ")
    monkeypatch.setattr(sdk.shutil, "which", lambda name: None)
    with pytest.raises(LinguaForgeError, match="Wine"):
        sdk.materialize_game_engine_sdk(game, tmp_path / "engine-copy")


def test_run_translates_oserror_to_linguaforge_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sdk_root = _make_sdk(tmp_path / "sdk")

    def boom(*args, **kwargs):
        raise OSError("[WinError 193] Formato EXE erróneo")

    monkeypatch.setattr(sdk.subprocess, "run", boom)
    with pytest.raises(LinguaForgeError, match="WinError 193"):
        sdk.run(sdk_root, tmp_path, ["lint"])


def test_materialize_windows_native_uses_packaged_python(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    game = tmp_path / "juego"
    (game / "renpy").mkdir(parents=True)
    lib = game / "lib" / "py3-windows-x86_64"
    lib.mkdir(parents=True)
    python = lib / "python.exe"
    python.write_bytes(b"MZ")
    (game / "renpy.py").write_text("print('renpy')\n", encoding="utf-8")
    (game / "Game.exe").write_bytes(b"MZ")
    monkeypatch.setattr(sdk.portability, "is_windows", lambda windows=None: True)
    monkeypatch.setattr(
        sdk.portability,
        "engine_command_prefix",
        lambda root: [str(python), str(root / "renpy.py")],
    )
    destination = tmp_path / "engine-copy"
    result = sdk.materialize_game_engine_sdk(game, destination)
    assert result == destination
    assert (destination / "renpy.py").is_file()
    assert (destination / "Game.exe").is_file()
    assert not (destination / "renpy.sh").exists()
