# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller en modo carpeta para LinguaForge (Windows).

Uso desde la raíz del repositorio:

    pyinstaller --noconfirm --clean "port windows/build/LinguaForge.spec"

Variables opcionales:
    LF_PROJECT_ROOT  raíz del repositorio (por defecto, cwd)
    LF_ENTRYPOINT    entrada Python (por defecto, launchers/entrypoint.py)
"""

from pathlib import Path
import os

from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules, copy_metadata

root = Path(os.environ.get("LF_PROJECT_ROOT", Path.cwd())).resolve()
port_root = Path(os.environ.get("LF_PORT_ROOT", root / "port windows")).resolve()
entry = Path(
    os.environ.get("LF_ENTRYPOINT", port_root / "launchers" / "entrypoint.py")
).resolve()

datas = [
    (str(root / "scripts" / "lib"), "scripts/lib"),
    (str(root / "scripts" / "lf_gui_tk.py"), "scripts"),
    (str(root / "scripts" / "linguaforge_gui.sh"), "scripts"),
    (str(root / "docs"), "docs"),
    (str(port_root / "launchers"), "launchers"),
]
binaries = []
hiddenimports = [
    "tkinter",
    "tkinter.ttk",
    "tkinter.filedialog",
    "tkinter.messagebox",
    "sqlite3",
    "PIL",
    "PIL.Image",
    "PIL.ImageDraw",
    "PIL.ImageFont",
]
for package in (
    "ctranslate2",
    "sentencepiece",
    "argostranslate",
    "stanza",
    "torch",
):
    try:
        package_datas, package_binaries, package_hidden = collect_all(package)
    except Exception:
        continue
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hidden

datas += collect_data_files("linguaforge")
datas += copy_metadata("linguaforge")
hiddenimports += collect_submodules("tkinter")
hiddenimports += collect_submodules("linguaforge")

a = Analysis(
    [str(entry)],
    pathex=[str(root / "src"), str(root), str(port_root / "launchers")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe_gui = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LinguaForge",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
exe_cli = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="LinguaForgeCLI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe_gui,
    exe_cli,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="LinguaForge",
)
