#!/usr/bin/env python3
r"""Instalador de modelos OPUS-MT sin curl/jq, para Linux y Windows.

Uso:
    python scripts/install_models.py --model base
    python scripts/install_models.py --model big --dry-run
    python scripts/install_models.py --model all --dir D:\modelos

La descarga real la hace ``ct2-transformers-converter``; la consulta de
tamaño/metadatos usa ``urllib``. No hay dependencias de shell.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from linguaforge import platform as portability

MODELS = {
    "base": ("Helsinki-NLP/opus-mt-en-es", "opus-mt-en-es", "Hello, how are you?"),
    "big": (
        "Helsinki-NLP/opus-mt-tc-big-en-es",
        "opus-mt-tc-big-en-es",
        "Hello, how are you?",
    ),
    "ru": ("Helsinki-NLP/opus-mt-ru-es", "opus-mt-ru-es", "Привет, как дела?"),
}


def _say(message: str) -> None:
    print(message, file=sys.stderr)


def _progress(percent: int, message: str) -> None:
    print(f"PROGRESS {percent} {message}", flush=True)


def _hf_size(repo: str) -> int | None:
    if os.environ.get("LF_MODELS_OFFLINE") == "1":
        return None
    url = f"https://huggingface.co/api/models/{repo}?blobs=true"
    try:
        with urllib.request.urlopen(url, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))
        return sum(int(item.get("size") or 0) for item in data.get("siblings", []))
    except Exception:
        return None


def _free_bytes(path: Path) -> int:
    probe = path
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    try:
        return shutil.disk_usage(probe).free
    except OSError:
        return 0


def _check_space(destination: Path, size: int | None) -> None:
    if not size:
        return
    free = _free_bytes(destination.parent)
    if free and free < size:
        raise SystemExit(
            f"espacio insuficiente en {destination.parent}: "
            f"necesario {size} bytes, libre {free}"
        )


def _converter() -> list[str]:
    found = shutil.which("ct2-transformers-converter")
    if found:
        return [found]
    try:
        import ctranslate2  # noqa: F401
    except Exception as exc:
        raise SystemExit(
            "falta ct2-transformers-converter; instala ctranslate2"
        ) from exc
    return [sys.executable, "-m", "ctranslate2.converters.transformers"]


def _install_one(
    model: str,
    destination: Path,
    *,
    assume_yes: bool,
    dry_run: bool,
) -> None:
    repo, name, _source = MODELS[model]
    final = destination / name
    if (final / "model.bin").is_file():
        _say(f"{name}: ya instalado")
        return
    size = None if dry_run else _hf_size(repo)
    if size:
        _say(f"{name}: tamaño aproximado {size / (1024 * 1024):.1f} MiB")
    if dry_run:
        _say(f"{name}: se instalaría en {final} desde {repo}")
        return
    if not assume_yes and sys.stdin.isatty():
        answer = input(f"¿Instalar {repo} en {final}? [s/N] ")
        if answer.strip().lower() not in {"s", "si", "sí", "y", "yes"}:
            raise SystemExit("cancelado por el usuario")
    _check_space(final, size)
    destination.mkdir(parents=True, exist_ok=True)
    temporary = portability.make_temp("linguaforge-models-")
    try:
        output = temporary / name
        args = _converter()
        args += [
            "--model",
            repo,
            "--output_dir",
            str(output),
            "--quantization",
            "int8",
            "--copy_files",
            "source.spm",
            "target.spm",
        ]
        _progress(35, f"{name}: descargando y convirtiendo")
        completed = subprocess.run(args, check=False)
        if completed.returncode != 0:
            raise SystemExit(f"falló la conversión de {name}")
        if final.exists():
            shutil.rmtree(final)
        shutil.copytree(output, final)
        info = {
            "origin": repo,
            "license": "CC-BY-4.0",
            "installed_at": datetime.now(timezone.utc)
            .replace(microsecond=0)
            .isoformat(),
            "quantization": "int8",
            "model": name,
        }
        (final / "model_info.json").write_text(
            json.dumps(info, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        _progress(100, f"{name}: instalado en {final}")
    finally:
        portability.cleanup_temp(temporary, "linguaforge-models-")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=["base", "big", "ru", "all"], default="base")
    parser.add_argument("--dir")
    parser.add_argument("--yes", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    destination = (
        Path(args.dir).expanduser()
        if args.dir
        else portability.models_dir() / "opus-mt"
    )
    selected = ["base", "big", "ru"] if args.model == "all" else [args.model]
    _progress(0, "plan: " + ", ".join(selected))
    for model in selected:
        _install_one(
            model,
            destination,
            assume_yes=args.yes,
            dry_run=args.dry_run,
        )
    _progress(100, "dry-run: no se descargó nada" if args.dry_run else "listo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
