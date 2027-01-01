"""Entrada única del port: GUI, CLI o backend headless."""

from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path


def _bundle_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def _scripts_dir() -> Path:
    root = _bundle_root()
    if getattr(sys, "frozen", False):
        return root / "scripts"
    repo_candidate = root.parent / "scripts"
    if (repo_candidate / "lf_gui_tk.py").is_file():
        return repo_candidate
    local_candidate = root / "scripts"
    if (local_candidate / "lf_gui_tk.py").is_file():
        return local_candidate
    return repo_candidate


def _launchers_dir() -> Path:
    if getattr(sys, "frozen", False):
        return _bundle_root() / "launchers"
    return Path(__file__).resolve().parent


def _utf8_stdio() -> None:
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _is_cli_exe() -> bool:
    return Path(sys.executable).stem.lower().endswith("cli")


def _set_portable_root() -> None:
    if getattr(sys, "frozen", False):
        os.environ.setdefault("LINGUAFORGE_PORTABLE", str(Path(sys.executable).parent))


def _run_gui(scripts: Path, launchers: Path, args: list[str]) -> int:
    sys.path.insert(0, str(scripts / "lib"))
    sys.argv = [str(scripts / "lf_gui_tk.py"), *args]
    os.environ["LF_GUI_SCRIPT"] = str(launchers / "gui_backend.py")
    os.environ.setdefault("PYTHONUTF8", "1")
    if getattr(sys, "frozen", False):
        cli = Path(sys.executable).with_name("LinguaForgeCLI.exe")
        if cli.is_file():
            os.environ["LF_BACKEND_EXE"] = str(cli)
    try:
        runpy.run_path(str(scripts / "lf_gui_tk.py"), run_name="__main__")
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else (0 if code is None else 1)
    return 0


def _run_backend(index: int) -> int:
    if index + 1 >= len(sys.argv):
        print("error: falta la ruta del backend tras --backend", file=sys.stderr)
        return 2
    raw = Path(sys.argv[index + 1])
    if raw.is_absolute():
        candidates = [raw]
    else:
        candidates = [raw, _launchers_dir() / raw]
        if getattr(sys, "frozen", False):
            candidates.extend(
                [
                    Path.cwd() / raw,
                    Path(sys.executable).resolve().parent / raw,
                ]
            )
    backend = next((c.resolve() for c in candidates if c.is_file()), None)
    if backend is None:
        print(
            f"error: no existe el backend: {candidates[0].resolve()}",
            file=sys.stderr,
        )
        return 2
    sys.argv = [str(backend), *sys.argv[index + 2 :]]
    try:
        runpy.run_path(str(backend), run_name="__main__")
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else (0 if code is None else 1)
    return 0


def main() -> int:
    _utf8_stdio()
    _set_portable_root()
    if "--backend" in sys.argv:
        return _run_backend(sys.argv.index("--backend"))

    scripts = _scripts_dir()
    launchers = _launchers_dir()

    if "--gui" in sys.argv:
        args = [arg for arg in sys.argv[1:] if arg != "--gui"]
        return _run_gui(scripts, launchers, args)
    if getattr(sys, "frozen", False) and not _is_cli_exe() and len(sys.argv) == 1:
        return _run_gui(scripts, launchers, [])

    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    source = _bundle_root().parent / "src"
    if not getattr(sys, "frozen", False) and source.is_dir():
        if str(source) not in sys.path:
            sys.path.insert(0, str(source))
    from linguaforge.cli import main as cli_main

    return cli_main()


if __name__ == "__main__":
    raise SystemExit(main())
