"""CLI de LinguaForge."""

from __future__ import annotations

import argparse
import csv
import importlib
import importlib.metadata
import json
import os
import platform
import re
import shutil
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any

from linguaforge.core import pipeline
from linguaforge.core.errors import (
    EngineNotFoundError,
    LinguaForgeError,
    ProviderUnavailableError,
)
from linguaforge.core.glossary import Glossary
from linguaforge.core.models import TranslationUnit
from linguaforge.core.plugin_loader import (
    discover_engine_plugins,
    select_engine,
)
from linguaforge import platform as portability
from linguaforge.core.project import Project
from linguaforge.core.translation_memory import TranslationMemory
from linguaforge.plugins.renpy.capture import remove_capture_files
from linguaforge.providers.manual_provider import ManualProvider


class _CliArgumentError(Exception):
    """Error de argumentos que la CLI convierte en código 2."""


_EXTRACTION_MIN_RATIO = 0.80


class _GameIncompatibleError(LinguaForgeError):
    """Ninguna estrategia de extracción pudo cargar el juego."""

    exit_code = 9


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _CliArgumentError(message)


def _build_parser() -> _Parser:
    parser = _Parser(prog="linguaforge")
    parser.add_argument("--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)

    detect = sub.add_parser("detect")
    detect.add_argument("path")
    detect.set_defaults(func=_cmd_detect)

    init = sub.add_parser("init")
    init.add_argument("game_path")
    init.add_argument("--project", required=True)
    init.add_argument("--src", default="en")
    init.add_argument("--tgt", default="es")
    init.add_argument("--engine", default="auto")
    init.set_defaults(func=_cmd_init)

    extract = sub.add_parser("extract")
    extract.add_argument("--project", required=True)
    extract.add_argument("--sdk")
    extract.add_argument("--game-engine", action="store_true")
    extract.add_argument("--tolerant-imports", action="store_true")
    extract.set_defaults(func=_cmd_extract)

    translate = sub.add_parser("translate")
    translate.add_argument("--project", required=True)
    translate.add_argument("--chain")
    translate.add_argument("--force", action="store_true")
    translate.add_argument("--offline", action="store_true")
    translate.add_argument(
        "--opus-variant", choices=["auto", "base", "big", "ru"]
    )
    translate.add_argument(
        "--profile",
        choices=["default", "bajo", "medio", "alto", "gpu"],
        default="default",
    )
    translate.add_argument(
        "--shared",
        action="store_true",
        help="usa también la TM y el glosario compartidos entre proyectos",
    )
    translate.set_defaults(func=_cmd_translate)

    inject = sub.add_parser("inject")
    inject.add_argument("--project", required=True)
    inject.add_argument("--sdk")
    inject.add_argument("--game-path")
    inject.add_argument("--yes", action="store_true")
    inject.add_argument("--overwrite", action="store_true")
    inject.add_argument("--set-default-language", action="store_true")
    inject.add_argument("--dry-run", action="store_true")
    inject.add_argument("--capture", action="store_true")
    inject.add_argument("--publish-language")
    inject.add_argument("--alias-language")
    inject.set_defaults(func=_cmd_inject)

    harvest = sub.add_parser("harvest")
    harvest.add_argument("project")
    harvest.add_argument("--from", dest="capture_file")
    harvest.add_argument("--chain")
    harvest.add_argument("--offline", action="store_true")
    harvest.add_argument("--dry-run", action="store_true")
    harvest.add_argument("--include-uncertain", action="store_true")
    harvest.add_argument(
        "--opus-variant", choices=["auto", "base", "big", "ru"]
    )
    harvest.add_argument(
        "--shared",
        action="store_true",
        help="usa también la TM y el glosario compartidos entre proyectos",
    )
    harvest.set_defaults(func=_cmd_harvest)

    images = sub.add_parser("images")
    images_sub = images.add_subparsers(dest="images_command", required=True)
    images_scan = images_sub.add_parser("scan")
    images_scan.add_argument("--project", required=True)
    images_scan.add_argument("--game-path")
    images_scan.add_argument(
        "--min-confidence", type=float, default=70.0
    )
    images_scan.add_argument("--limit", type=int)
    images_scan.add_argument("--output")
    images_scan.add_argument("--offline", action="store_true")
    images_scan.add_argument("--ocr-language")
    images_scan.add_argument("--include-rpa", action="store_true")
    images_scan.set_defaults(func=_cmd_images_scan)
    images_apply = images_sub.add_parser("apply")
    images_apply.add_argument("--project", required=True)
    images_apply.add_argument("--game-path", required=True)
    images_apply.add_argument("--report")
    images_apply.add_argument("--all", action="store_true")
    images_apply.add_argument("--dry-run", action="store_true")
    images_apply.add_argument("--font")
    images_apply.set_defaults(func=_cmd_images_apply)

    review = sub.add_parser("review")
    review_sub = review.add_subparsers(dest="review_command", required=True)
    review_export = review_sub.add_parser("export")
    review_export.add_argument("--project", required=True)
    review_export.add_argument("--format", choices=["csv", "po"], default="csv")
    review_export.set_defaults(func=_cmd_review_export)
    review_import = review_sub.add_parser("import")
    review_import.add_argument("file")
    review_import.add_argument("--project", required=True)
    review_import.add_argument(
        "--shared",
        action="store_true",
        help="guarda las revisiones también en la TM compartida",
    )
    review_import.set_defaults(func=_cmd_review_import)

    glossary = sub.add_parser("glossary")
    glossary_sub = glossary.add_subparsers(dest="glossary_command", required=True)
    glossary_import = glossary_sub.add_parser("import")
    glossary_import.add_argument("file")
    glossary_import.add_argument("--project", required=True)
    glossary_import.add_argument(
        "--shared", action="store_true",
        help="guarda el glosario también como glosario compartido",
    )
    glossary_import.set_defaults(func=_cmd_glossary_import)
    glossary_export = glossary_sub.add_parser("export")
    glossary_export.add_argument("file")
    glossary_export.add_argument("--project", required=True)
    glossary_export.add_argument(
        "--shared", action="store_true",
        help="exporta el glosario compartido",
    )
    glossary_export.set_defaults(func=_cmd_glossary_export)

    tm = sub.add_parser("tm")
    tm_sub = tm.add_subparsers(dest="tm_command", required=True)
    tm_import = tm_sub.add_parser("import")
    tm_import.add_argument("file")
    tm_import.add_argument("--project", required=True)
    tm_import.add_argument(
        "--shared", action="store_true",
        help="importa también en la TM compartida",
    )
    tm_import.set_defaults(func=_cmd_tm_import)
    tm_export = tm_sub.add_parser("export")
    tm_export.add_argument("file")
    tm_export.add_argument("--project", required=True)
    tm_export.add_argument(
        "--shared", action="store_true",
        help="exporta la TM compartida",
    )
    tm_export.set_defaults(func=_cmd_tm_export)

    models = sub.add_parser("models")
    models_sub = models.add_subparsers(dest="models_command", required=True)
    install = models_sub.add_parser("install")
    install.add_argument("model", choices=["argos"])
    install.add_argument("--src", default="en")
    install.add_argument("--tgt", default="es")
    install.set_defaults(func=_cmd_models_install)

    doctor = sub.add_parser("doctor")
    doctor.set_defaults(func=_cmd_doctor)

    doctor_game = sub.add_parser("doctor-game")
    doctor_game.add_argument("path")
    doctor_game.add_argument("--json", action="store_true")
    doctor_game.add_argument("--sdk")
    doctor_game.set_defaults(func=_cmd_doctor_game)
    return parser


def _project(directory: str) -> Project:
    path = Path(directory).expanduser()
    projects_dir = portability.projects_dir()
    if not path.exists():
        raise LinguaForgeError(
            f"el proyecto {path} no existe; "
            f"sugerencia: revisa {projects_dir}"
        )
    if not path.is_dir():
        raise LinguaForgeError(
            f"el proyecto {path} no es un directorio; "
            f"sugerencia: revisa {projects_dir}"
        )
    config = path / "linguaforge.toml"
    if not config.is_file():
        raise LinguaForgeError(
            f"no es un proyecto de LinguaForge (falta {config}); "
            f"sugerencia: revisa {projects_dir}"
        )
    return Project.load(path)


def _cmd_detect(args: argparse.Namespace) -> int:
    engines = discover_engine_plugins()
    engine, detected = select_engine(Path(args.path).expanduser(), engines)
    print(f"{engine.id} {detected.confidence:.2f}")
    return 0


def _cmd_init(args: argparse.Namespace) -> int:
    project = Project.create(
        args.project,
        args.game_path,
        src=args.src,
        tgt=args.tgt,
        engine=args.engine,
    )
    project.close()
    print(f"proyecto: {Path(args.project)}")
    return 0


def _configured_sdk(project: Project) -> str | None:
    options = project.config.engine_options.get("renpy", {})
    raw = options.get("sdk_path")
    return str(raw) if isinstance(raw, str) and raw.strip() else None


def _warn_sdk_mismatch(game_version, sdk_path: str) -> None:
    from linguaforge.plugins.renpy.sdk import get_version, version_text

    sdk_version = get_version(Path(sdk_path))
    if (
        game_version is not None
        and sdk_version is not None
        and tuple(game_version[:2]) != tuple(sdk_version[:2])
    ):
        print(
            "aviso: El juego usa Ren'Py "
            f"{version_text(game_version)}; el SDK es "
            f"{version_text(sdk_version)}. Puede fallar.",
            file=sys.stderr,
        )


_TOLERANT_SITECUSTOMIZE = r"""
import os
import sys
import types

_LOG = os.environ.get("LF_TOLERANT_LOG")

def _log(name):
    if _LOG:
        with open(_LOG, "a") as handle:
            handle.write(name + "\n")

class _Stub(types.ModuleType):
    def __init__(self, name):
        types.ModuleType.__init__(self, name)
        self.__path__ = []

    def __getattr__(self, name):
        child = _Stub(self.__name__ + "." + name)
        setattr(self, name, child)
        return child

    def __call__(self, *args, **kwargs):
        return _Stub(self.__name__ + "()")

class _Loader(object):
    def __init__(self, name):
        self.name = name

    def create_module(self, spec):
        return _Stub(self.name)

    def exec_module(self, module):
        _log(self.name)
        return None

    def load_module(self, fullname):
        if fullname in sys.modules:
            return sys.modules[fullname]
        module = _Stub(fullname)
        module.__loader__ = self
        sys.modules[fullname] = module
        _log(fullname)
        return module

class _Finder(object):
    def find_module(self, fullname, path=None):
        return None if fullname in sys.modules else self

    def load_module(self, fullname):
        return _Loader(fullname).load_module(fullname)

    def find_spec(self, fullname, path=None, target=None):
        if fullname in sys.modules:
            return None
        try:
            import importlib.util
            return importlib.util.spec_from_loader(
                fullname, _Loader(fullname)
            )
        except Exception:
            return None

sys.meta_path.append(_Finder())
"""


def _fallbackable(message: str) -> bool:
    return any(
        token in message
        for token in (
            "No module named",
            "ModuleNotFoundError",
            "box_wrap",
            "keyword argument",
            "SyntaxError",
            "parse",
            "Couldn't find file",
            "No such file or directory",
            "FileNotFoundError",
            "IOError",
        )
    )


def _tolerant_applicable(message: str) -> bool:
    text = message.lower()
    return (
        "no module named" in text
        or "modulenotfounderror" in text
        or "módulos propios" in text
    )


def _setup_tolerant() -> tuple[Path, str | None, str | None, str]:
    directory = Path(tempfile.mkdtemp(prefix="linguaforge-tolerant-"))
    log = directory / "modules.log"
    (directory / "sitecustomize.py").write_text(
        _TOLERANT_SITECUSTOMIZE, encoding="utf-8"
    )
    previous_path = os.environ.get("PYTHONPATH")
    previous_log = os.environ.get("LF_TOLERANT_LOG")
    os.environ["PYTHONPATH"] = (
        str(directory)
        + (os.pathsep + previous_path if previous_path else "")
    )
    os.environ["LF_TOLERANT_LOG"] = str(log)
    return directory, previous_path, previous_log, str(log)


def _restore_tolerant(
    directory: Path,
    previous_path: str | None,
    previous_log: str | None,
) -> None:
    if previous_path is None:
        os.environ.pop("PYTHONPATH", None)
    else:
        os.environ["PYTHONPATH"] = previous_path
    if previous_log is None:
        os.environ.pop("LF_TOLERANT_LOG", None)
    else:
        os.environ["LF_TOLERANT_LOG"] = previous_log
    shutil.rmtree(directory, ignore_errors=True)


def _cmd_extract(args: argparse.Namespace) -> int:
    from linguaforge.plugins.renpy.sdk import (
        detect_game_engine_version,
        discover_sdks,
        materialize_game_engine_sdk,
        recommend_sdk,
    )

    project = _project(args.project)
    previous_units = []
    try:
        previous_units = project.load_units()
    except LinguaForgeError:
        previous_units = []
    previous_engine = project.engine_id
    previous_translated = sum(
        1 for unit in previous_units if unit.target is not None
    )
    temp_sdk: Path | None = None
    tolerant_modules: list[str] = []
    tolerant_dir: Path | None = None
    tolerant_previous_path: str | None = None
    tolerant_previous_log: str | None = None
    tolerant_log = ""
    previous_version = os.environ.get("LINGUAFORGE_GAME_VERSION")
    strategies: list[str] = []
    strategy_used = "SDK"
    result = None
    try:
        game_version = detect_game_engine_version(project.game_path)
        if game_version is not None:
            os.environ["LINGUAFORGE_GAME_VERSION"] = ".".join(
                str(part) for part in game_version
            )
        if args.tolerant_imports:
            (
                tolerant_dir,
                tolerant_previous_path,
                tolerant_previous_log,
                tolerant_log,
            ) = _setup_tolerant()
            print(
                "aviso: extracción tolerante: módulos ausentes se "
                "sustituirán solo en la copia",
                file=sys.stderr,
            )

        def run_strategy(sdk_path: str | None):
            for _attempt in range(6):
                engine_options = project.config.engine_options.setdefault(
                    "renpy", {}
                )
                if args.tolerant_imports:
                    engine_options["tolerant_modules"] = list(
                        tolerant_modules
                    )
                try:
                    return pipeline.extract(project, sdk=sdk_path), None
                except LinguaForgeError as exc:
                    if args.tolerant_imports:
                        match = re.search(
                            r"No module named ['\"]?([A-Za-z0-9_.]+)",
                            str(exc),
                        )
                        if (
                            match is not None
                            and match.group(1) not in tolerant_modules
                        ):
                            tolerant_modules.append(match.group(1))
                            print(
                                "aviso: import ausente tolerado: "
                                + match.group(1),
                                file=sys.stderr,
                            )
                            continue
                    return None, exc
            return None, LinguaForgeError(
                "demasiados imports ausentes para extracción tolerante"
            )

        def auto_tolerant(sdk_path, error, label):
            nonlocal tolerant_dir, tolerant_previous_path
            nonlocal tolerant_previous_log, tolerant_log, strategy_used
            if args.tolerant_imports or not _tolerant_applicable(str(error)):
                return None
            args.tolerant_imports = True
            (
                tolerant_dir,
                tolerant_previous_path,
                tolerant_previous_log,
                tolerant_log,
            ) = _setup_tolerant()
            print(
                "aviso: el SDK falló por módulos propios; reintentando "
                "automáticamente con extracción tolerante (puede ser parcial)",
                file=sys.stderr,
            )
            result, retry_error = run_strategy(sdk_path)
            if result is None:
                strategies.append(f"tolerante: {retry_error}")
                return None
            strategy_used = f"{label} (tolerante)"
            return result

        def sdk_fallback(reason: str):
            nonlocal strategy_used
            configured = _configured_sdk(project)
            sdks = discover_sdks([configured] if configured else [])
            fallback = configured
            if game_version is not None:
                recommendation = recommend_sdk(game_version, sdks)
                if recommendation is not None:
                    fallback = str(recommendation["path"])
            print(
                "aviso: no se pudo usar el motor del juego "
                f"({reason}); usando el SDK de Ren'Py",
                file=sys.stderr,
            )
            result, error = run_strategy(fallback)
            if result is None:
                strategies.append(f"SDK: {error}")
                result = auto_tolerant(
                    fallback, error, "SDK (motor del juego no nativo)"
                )
            if result is not None:
                strategy_used = "SDK (motor del juego no nativo)"
            return result

        if args.game_engine and args.sdk:
            print(
                "error: --game-engine y --sdk son incompatibles",
                file=sys.stderr,
            )
            return 2

        if args.game_engine:
            temp_sdk = Path(
                tempfile.mkdtemp(prefix="linguaforge-game-engine-")
            )
            try:
                materialize_game_engine_sdk(project.game_path, temp_sdk)
            except LinguaForgeError as exc:
                strategies.append(f"motor del juego: {exc}")
                result = sdk_fallback(str(exc))
                if result is None:
                    raise _GameIncompatibleError(
                        "No se pudo extraer el juego. Estrategias probadas: "
                        + "; ".join(strategies)
                    ) from exc
            else:
                sdk = str(temp_sdk)
                print(
                    "aviso: usando una copia del motor del propio juego "
                    "(opt-in, fuera del original)",
                    file=sys.stderr,
                )
                result, error = run_strategy(sdk)
                if result is None:
                    strategies.append(f"motor del juego: {error}")
                    result = auto_tolerant(sdk, error, "motor del juego")
                    if result is None:
                        result = sdk_fallback(str(error))
                    if result is None:
                        raise _GameIncompatibleError(
                            "No se pudo extraer el juego. Estrategias probadas: "
                            + "; ".join(strategies)
                        ) from error
                if strategy_used == "SDK":
                    strategy_used = "motor del juego"
        elif args.sdk:
            sdk = args.sdk
            _warn_sdk_mismatch(game_version, sdk)
            result, error = run_strategy(sdk)
            if result is None:
                strategies.append(f"SDK {sdk}: {error}")
                result = auto_tolerant(sdk, error, "SDK explícito")
                if result is None:
                    raise error  # type: ignore[misc]
            if strategy_used == "SDK":
                strategy_used = "SDK explícito"
        else:
            configured = _configured_sdk(project)
            sdks = discover_sdks([configured] if configured else [])
            if game_version is None:
                sdk = None
            else:
                recommendation = recommend_sdk(game_version, sdks)
                if recommendation is None:
                    sdk = None
                else:
                    sdk = str(recommendation["path"])
                    if recommendation["warning"]:
                        print(
                            f"aviso: {recommendation['warning']}",
                            file=sys.stderr,
                        )
            result, error = run_strategy(sdk)
            if result is None:
                strategies.append(f"SDK recomendado: {error}")
                if _tolerant_applicable(str(error)):
                    result = auto_tolerant(sdk, error, "SDK recomendado")
                if result is None and not _fallbackable(str(error)):
                    raise error  # type: ignore[misc]
            else:
                strategy_used = "SDK recomendado"

        if result is None:
            print(
                "aviso: Reintentando con el motor del juego en una copia",
                file=sys.stderr,
            )
            temp_sdk = Path(
                tempfile.mkdtemp(prefix="linguaforge-game-engine-")
            )
            try:
                materialize_game_engine_sdk(project.game_path, temp_sdk)
            except LinguaForgeError as exc:
                strategies.append(f"motor del juego: {exc}")
                raise _GameIncompatibleError(
                    "No se pudo extraer el juego. Estrategias probadas: "
                    + "; ".join(strategies)
                ) from exc
            result, error = run_strategy(str(temp_sdk))
            if result is None:
                strategies.append(f"motor del juego: {error}")
                result = auto_tolerant(
                    str(temp_sdk), error, "motor del juego"
                )
                if result is None:
                    raise _GameIncompatibleError(
                        "No se pudo extraer el juego. Estrategias probadas: "
                        + "; ".join(strategies)
                    ) from error
            if strategy_used == "SDK":
                strategy_used = "motor del juego"

        if tolerant_log and Path(tolerant_log).is_file():
            modules = sorted(
                {
                    line.strip()
                    for line in Path(tolerant_log).read_text(
                        encoding="utf-8"
                    ).splitlines()
                    if line.strip()
                }
            )
            if modules:
                print(
                    "aviso: extracción tolerante: módulos sustituidos: "
                    + ", ".join(modules),
                    file=sys.stderr,
                )
                print(
                    "aviso: el resultado puede ser parcial; revisa el "
                    "informe doctor-game",
                    file=sys.stderr,
                )
    finally:
        if previous_version is None:
            os.environ.pop("LINGUAFORGE_GAME_VERSION", None)
        else:
            os.environ["LINGUAFORGE_GAME_VERSION"] = previous_version
        if tolerant_dir is not None:
            _restore_tolerant(
                tolerant_dir, tolerant_previous_path, tolerant_previous_log
            )
        if temp_sdk is not None:
            shutil.rmtree(temp_sdk, ignore_errors=True)
        project.close()
    if (
        previous_translated
        and len(result.units)
        < max(1, int(previous_translated * _EXTRACTION_MIN_RATIO))
    ):
        project.save_units(previous_units, engine=previous_engine)
        print(
            "error: la nueva extracción obtuvo muchas menos unidades que "
            "las ya traducidas; no se sobrescribió el proyecto "
            f"({len(result.units)} nuevas frente a {previous_translated} "
            "traducidas).",
            file=sys.stderr,
        )
        return 8
    from collections import Counter

    kinds = Counter(unit.kind for unit in result.units)
    print(f"estrategia: {strategy_used}")
    print(
        "tipos: "
        + ", ".join(
            f"{kind}={kinds[kind]}"
            for kind in sorted(kinds)
        )
    )
    print(f"unidades: {len(result.units)}")
    for warning in result.warnings:
        print(f"aviso: {warning}", file=sys.stderr)
    return 0

def _cmd_harvest(args: argparse.Namespace) -> int:
    from linguaforge.plugins.renpy.capture import (
        find_capture,
        harvest_units,
        load_capture,
    )

    project = _project(args.project)
    chain = (
        [part.strip() for part in args.chain.split(",") if part.strip()]
        if args.chain
        else None
    )
    try:
        if args.capture_file:
            capture_path = Path(args.capture_file).expanduser()
            tried = [capture_path]
        else:
            capture_path, tried = find_capture(
                project.game_path, project.path
            )
        if capture_path is None or not capture_path.is_file():
            print(
                "error: no se encontró la captura; activa el modo de captura, "
                "juega la copia y recorre los menús en una sola sesión",
                file=sys.stderr,
            )
            for path in tried:
                print(f"  probado: {path}", file=sys.stderr)
            return 2
        print(f"captura: {capture_path}")
        try:
            strings = load_capture(capture_path)
        except (OSError, ValueError) as exc:
            print(f"error: captura inválida: {exc}", file=sys.stderr)
            return 2
        if not strings:
            print(
                "aviso: la captura está vacía; activa el modo de captura, "
                "juega la copia y recorre los menús",
                file=sys.stderr,
            )
        units = project.load_units()
        previous_ids = {unit.id for unit in units}
        merged, report = harvest_units(
            project.game_path,
            units,
            strings,
            include_uncertain=args.include_uncertain,
        )
        new_ids = {unit.id for unit in merged} - previous_ids
        targets: set[str] = set()
        if report["new"] and not args.dry_run:
            project.save_units(merged)
            translate_options: dict[str, Any] = {}
            if args.opus_variant:
                translate_options["opus_variant"] = args.opus_variant
            if getattr(args, "shared", False):
                translate_options["shared"] = True
            translated = pipeline.translate(
                project,
                chain=chain,
                offline=args.offline,
                **translate_options,
            )
            targets = {
                unit.id
                for unit in translated.units
                if unit.target is not None
            }
    finally:
        project.close()
    filtered = ", ".join(
        f"{cause}={count}"
        for cause, count in sorted(report["filtered"].items())
    )
    print(f"captura leídas: {report['read']}")
    print(f"filtradas: {filtered or 'ninguna'}")
    print(f"nuevas: {report['new']}")
    print(
        "traducidas: "
        + str(
            sum(
                1
                for unit in merged
                if unit.id in targets and unit.id in new_ids
            )
        )
    )
    if args.dry_run:
        print("dry-run: no se escribió nada")
    return 0


def _cmd_translate(args: argparse.Namespace) -> int:
    project = _project(args.project)
    chain = (
        [part.strip() for part in args.chain.split(",") if part.strip()]
        if args.chain
        else None
    )
    try:
        report = pipeline.translate(
            project,
            chain=chain,
            force=args.force,
            offline=args.offline,
            opus_variant=args.opus_variant,
            performance=args.profile,
            shared=True if args.shared else None,
        )
    finally:
        project.close()
    translated = sum(1 for unit in report.units if unit.target is not None)
    print(f"unidades: {len(report.units)}; con target: {translated}")
    for warning in report.warnings:
        print(f"aviso: {warning}", file=sys.stderr)
    return 0


def _cli_game_base(path: Path) -> Path:
    """Normaliza una ruta de juego: si es la propia carpeta game/, usa su padre."""
    if path.name == "game" and path.is_dir() and not (path / "game").is_dir():
        return path.parent
    return path


def _validated_inject_path(project: Project, raw: str) -> Path | None:
    """Valida `--game-path`: existe, contiene game/ y el motor se reconoce."""
    target = Path(raw).expanduser()
    try:
        target = target.resolve()
    except OSError as exc:
        print(f"error: --game-path no se puede resolver: {exc}", file=sys.stderr)
        return None
    if not target.is_dir():
        print(
            f"error: --game-path no existe o no es un directorio: {target}",
            file=sys.stderr,
        )
        return None
    if not (target / "game").is_dir() and not (
        target.name == "game" and target.is_dir()
    ):
        print(
            f"error: --game-path no contiene una carpeta game/: {target}",
            file=sys.stderr,
        )
        return None
    target = _cli_game_base(target)
    try:
        engines = discover_engine_plugins()
        engine, _detected = select_engine(target, engines)
    except Exception as exc:
        print(
            f"error: --game-path no es un juego reconocido: {target} ({exc})",
            file=sys.stderr,
        )
        return None
    expected = project.config.project.engine
    if expected and expected != "auto" and engine.id != expected:
        print(
            f"error: --game-path detectó el motor {engine.id}, pero el "
            f"proyecto usa {expected}",
            file=sys.stderr,
        )
        return None
    return target


def _confirm_original(target: Path) -> bool:
    """Pide confirmación explícita antes de escribir en el original."""
    print(
        "aviso: --game-path apunta al juego original del proyecto.",
        file=sys.stderr,
    )
    print(
        "aviso: los archivos se escribirán en el original, no en una copia.",
        file=sys.stderr,
    )
    print(f"aviso: ruta: {target}", file=sys.stderr)
    try:
        answer = input("¿Inyectar en el juego original? [s/N] ")
    except EOFError:
        return False
    return answer.strip().lower() in {"s", "si", "sí", "y", "yes"}


def _cmd_inject(args: argparse.Namespace) -> int:
    project = _project(args.project)
    original_value = project.config.project.game_path
    original_path = _cli_game_base(project.game_path.expanduser().resolve())
    target = original_path
    try:
        if args.game_path:
            target = _validated_inject_path(project, args.game_path)
            if target is None:
                return 2
            if target == original_path and not args.yes:
                if not _confirm_original(target):
                    print(
                        "error: inyección cancelada; el original no se tocó",
                        file=sys.stderr,
                    )
                    return 2
            project.config.project.game_path = str(target)
        if target == original_path and args.capture:
            print(
                "error: --capture no se permite sobre el juego original",
                file=sys.stderr,
            )
            return 2
        if args.capture:
            project.config.engine_options.setdefault("renpy", {})[
                "capture"
            ] = True
        report = pipeline.inject(
            project,
            sdk=args.sdk,
            overwrite=args.overwrite,
            dry_run=args.dry_run,
            set_default_language=args.set_default_language,
            publish_language=args.publish_language,
            alias_language=args.alias_language,
        )
    finally:
        project.config.project.game_path = original_value
        project.close()
    if not args.capture and target != original_path:
        removed = remove_capture_files(target, dry_run=args.dry_run)
        if removed:
            if args.dry_run:
                print(f"captura previa a retirar ({len(removed)} archivos)")
            else:
                print(f"captura previa retirada ({len(removed)} archivos)")
    if args.dry_run:
        print(f"destino: {target}")
        for path in report.written_files:
            print(f"archivo: {path}")
    elif args.game_path:
        print(f"destino: {target}")
    print(f"archivos: {len(report.written_files)}")
    if report.backup_path is not None:
        print(f"respaldo: {report.backup_path}")
    return 0


def _images_root(args: argparse.Namespace, project: Project) -> Path:
    root = Path(args.game_path).expanduser() if args.game_path else project.game_path
    root = root.resolve()
    if not (root / "game").is_dir() and not root.is_dir():
        raise LinguaForgeError(f"no se encontró la carpeta game/ en {root}")
    return _cli_game_base(root)


def _cmd_images_scan(args: argparse.Namespace) -> int:
    from linguaforge.plugins.renpy.image_translation import (
        report_payload,
        scan_root,
        translate_image_entries,
    )

    project = _project(args.project)
    try:
        root = _images_root(args, project)
        ocr_language = args.ocr_language or {
            "en": "eng",
            "ru": "rus",
            "es": "spa",
            "fr": "fra",
            "de": "deu",
        }.get(project.config.project.source_lang, "eng")
        entries = scan_root(
            root,
            min_confidence=args.min_confidence,
            limit=args.limit,
            language=ocr_language,
            include_rpa=args.include_rpa,
        )
        translate_image_entries(project, entries, offline=args.offline)
        payload = report_payload(entries, root)
        output = (
            Path(args.output).expanduser()
            if args.output
            else project.workspace / "images_scan.json"
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            __import__("json").dumps(payload, ensure_ascii=False, indent=2)
            + "\n",
            encoding="utf-8",
        )
        print(f"imágenes con texto: {payload['images_with_text']}")
        print(f"regiones: {payload['regions']}")
        print(f"seguras: {payload['safe_regions']}")
        print(f"informe: {output}")
        return 0
    finally:
        project.close()


def _cmd_images_apply(args: argparse.Namespace) -> int:
    from linguaforge.plugins.renpy.image_translation import (
        apply_scan,
        load_report,
    )

    project = _project(args.project)
    original = project.game_path.expanduser().resolve()
    try:
        target = _cli_game_base(Path(args.game_path).expanduser().resolve())
        original = _cli_game_base(original)
        if target == original:
            print(
                "error: no se puede aplicar imágenes sobre el juego original",
                file=sys.stderr,
            )
            return 2
        if not (target / "game").is_dir():
            print(
                f"error: --game-path no contiene game/: {target}",
                file=sys.stderr,
            )
            return 2
        report = (
            Path(args.report).expanduser()
            if args.report
            else project.workspace / "images_scan.json"
        )
        if not report.is_file():
            print(
                f"error: no existe el informe de imágenes: {report}",
                file=sys.stderr,
            )
            return 2
        entries = load_report(report)
        written, skipped, errors = apply_scan(
            target,
            entries,
            only_safe=not args.all,
            dry_run=args.dry_run,
            font_path=args.font,
        )
        for error in errors:
            print(f"aviso: {error}", file=sys.stderr)
        print(f"regiones aplicadas: {written}")
        print(f"imágenes omitidas: {skipped}")
        if args.dry_run:
            print("dry-run: no se escribió nada")
        return 0
    finally:
        project.close()


def _csv_text(units: list[TranslationUnit]) -> str:
    import io

    stream = io.StringIO(newline="")
    writer = csv.DictWriter(
        stream,
        fieldnames=["id", "status", "speaker", "source", "target", "notes"],
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(ManualProvider.export_rows(units))
    return stream.getvalue()


def _po_escape(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )


def _po_unescape(text: str) -> str:
    output: list[str] = []
    index = 0
    while index < len(text):
        char = text[index]
        if char != "\\" or index + 1 >= len(text):
            output.append(char)
            index += 1
            continue
        following = text[index + 1]
        mapping = {
            "n": "\n",
            "r": "\r",
            "t": "\t",
            '"': '"',
            "\\": "\\",
        }
        output.append(mapping.get(following, following))
        index += 2
    return "".join(output)


def _po_text(units: list[TranslationUnit], language: str = "es") -> str:
    safe_language = re.sub(r"[^A-Za-z0-9_-]", "", language or "es") or "es"
    lines = [
        'msgid ""',
        'msgstr ""',
        '"Content-Type: text/plain; charset=UTF-8\\n"',
        f'"Language: {safe_language}\\n"',
        "",
    ]
    for unit in units:
        lines.append(f'msgctxt "{_po_escape(unit.id)}"')
        lines.append(f'msgid "{_po_escape(unit.source)}"')
        lines.append(f'msgstr "{_po_escape(unit.target or "")}"')
        lines.append("")
    return "\n".join(lines)


def _parse_po(text: str) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    current: dict[str, str] = {}
    field: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            if not line and current:
                if current.get("id"):
                    entries.append(current)
                current = {}
                field = None
            continue
        match = re.match(r'^(msgctxt|msgid|msgstr)\s+"(.*)"$', line)
        if match is not None:
            field = match.group(1)
            value = _po_unescape(match.group(2))
            if field == "msgctxt":
                current["id"] = value
            elif field == "msgid":
                current["source"] = value
            else:
                current["target"] = value
            continue
        if line.startswith('"') and line.endswith('"') and field is not None:
            value = _po_unescape(line[1:-1])
            key = "id" if field == "msgctxt" else (
                "source" if field == "msgid" else "target"
            )
            current[key] = current.get(key, "") + value
    if current and current.get("id"):
        entries.append(current)
    return entries


def _cmd_review_export(args: argparse.Namespace) -> int:
    project = _project(args.project)
    units = project.load_units()
    project.close()
    if args.format == "po":
        sys.stdout.write(_po_text(units, project.config.project.target_lang))
    else:
        sys.stdout.write(_csv_text(units))
    return 0


def _cmd_review_import(args: argparse.Namespace) -> int:
    path = Path(args.file).expanduser()
    text = path.read_text(encoding="utf-8-sig")
    rows: list[dict[str, str]]
    if path.suffix.lower() == ".po":
        rows = _parse_po(text)
    else:
        import io

        reader = csv.DictReader(io.StringIO(text, newline=""))
        rows = list(reader)
    project = _project(args.project)
    try:
        report = pipeline.review_import(
            project,
            rows,
            shared=True if getattr(args, "shared", False) else None,
        )
    finally:
        project.close()
    print(
        f"actualizadas: {len(report.updated)}; "
        f"sin cambios: {report.unchanged}; "
        f"desconocidas: {len(report.unknown_ids)}"
    )
    return 0


def _cmd_glossary_import(args: argparse.Namespace) -> int:
    project = _project(args.project)
    try:
        glossary = Glossary.load(Path(args.file).expanduser())
        glossary.save(project.glossary_path)
        if getattr(args, "shared", False):
            shared_path = portability.shared_glossary_path()
            shared_path.parent.mkdir(parents=True, exist_ok=True)
            glossary.save(shared_path)
            print(f"glosario compartido: {shared_path}")
    finally:
        project.close()
    print(f"glosario importado: {project.glossary_path}")
    return 0


def _cmd_glossary_export(args: argparse.Namespace) -> int:
    project = _project(args.project)
    try:
        if getattr(args, "shared", False):
            source_path = portability.shared_glossary_path()
            if not source_path.is_file():
                raise LinguaForgeError(
                    f"no existe el glosario compartido: {source_path}"
                )
            Glossary.load(source_path).save(Path(args.file).expanduser())
        else:
            project.load_glossary().save(Path(args.file).expanduser())
    finally:
        project.close()
    print(f"glosario exportado: {args.file}")
    return 0


def _cmd_tm_import(args: argparse.Namespace) -> int:
    project = _project(args.project)
    try:
        source_file = Path(args.file).expanduser()
        suffix = source_file.suffix.lower()
        count = (
            project.tm.import_tmx(source_file)
            if suffix == ".tmx"
            else project.tm.import_csv(source_file)
        )
        if getattr(args, "shared", False):
            shared = TranslationMemory(
                portability.shared_tm_path(),
                project.config.project.source_lang,
                project.config.project.target_lang,
            )
            try:
                shared.import_tmx(source_file) if suffix == ".tmx" else shared.import_csv(source_file)
            finally:
                shared.close()
    finally:
        project.close()
    print(f"entradas importadas: {count}")
    return 0


def _cmd_tm_export(args: argparse.Namespace) -> int:
    project = _project(args.project)
    try:
        target_file = Path(args.file).expanduser()
        suffix = target_file.suffix.lower()
        if getattr(args, "shared", False):
            shared = project.shared_tm
            count = (
                shared.export_tmx(target_file)
                if suffix == ".tmx"
                else shared.export_csv(target_file)
            )
        else:
            count = (
                project.tm.export_tmx(target_file)
                if suffix == ".tmx"
                else project.tm.export_csv(target_file)
            )
    finally:
        project.close()
    print(f"entradas exportadas: {count}")
    return 0


def _install_argos(src: str, tgt: str) -> int:
    try:
        package = importlib.import_module("argostranslate.package")
    except Exception as exc:
        print(f"Argos no instalado: {exc}", file=sys.stderr)
        return 5

    installed = package.get_installed_packages()
    if any(
        entry.from_code == src and entry.to_code == tgt
        for entry in installed
    ):
        print(f"paquete {src}→{tgt} ya instalado")
        return 0

    try:
        package.update_package_index()
        available = package.get_available_packages()
        selected = next(
            (
                entry
                for entry in available
                if entry.from_code == src and entry.to_code == tgt
            ),
            None,
        )
        if selected is None:
            print(f"paquete {src}→{tgt} no disponible", file=sys.stderr)
            return 5
        selected.download()
        selected.install()
    except Exception as exc:
        print(f"No se pudo instalar {src}→{tgt}: {exc}", file=sys.stderr)
        return 5
    print(f"paquete {src}→{tgt} instalado")
    return 0


def _cmd_models_install(args: argparse.Namespace) -> int:
    if args.model == "argos":
        return _install_argos(args.src, args.tgt)
    return 2


def _cmd_doctor_game(args: argparse.Namespace) -> int:
    path = Path(args.path).expanduser()
    if not path.is_dir():
        print(
            f"error: no existe o no es una carpeta: {path}",
            file=sys.stderr,
        )
        return 2
    from linguaforge.plugins.renpy.game_report import build_report, render_text

    report = build_report(path, sdk=args.sdk)
    if args.json:
        print(
            json.dumps(
                report,
                ensure_ascii=False,
                sort_keys=True,
                indent=2,
            )
        )
    else:
        print(render_text(report))
    return 0


def _cmd_doctor(args: argparse.Namespace) -> int:
    print(f"Python: {platform.python_version()}")

    try:
        sdk_module = importlib.import_module("linguaforge.plugins.renpy.sdk")
        sdk_path = sdk_module.locate_sdk()
        version = sdk_module.get_version(sdk_path)
        version_text = ".".join(str(part) for part in version) if version else "desconocida"
        print(f"SDK: {sdk_path} ({version_text})")
    except Exception:
        print("SDK: no encontrado")

    for module_name in ("argostranslate", "stanza"):
        try:
            print(
                f"{module_name}: "
                f"{importlib.metadata.version(module_name)}"
            )
        except Exception:
            print(f"{module_name}: no instalado")

    try:
        package = importlib.import_module("argostranslate.package")
        installed = package.get_installed_packages()
        pair = any(
            entry.from_code == "en" and entry.to_code == "es"
            for entry in installed
        )
        print(f"Argos en→es: {'sí' if pair else 'no'}")
    except Exception:
        print("Argos en→es: no")

    apertium = shutil.which("apertium")
    print(f"Apertium: {apertium or 'no encontrado'}")

    try:
        engines = discover_engine_plugins()
        print(
            "motores: "
            + (", ".join(f"{engine.id}(api {engine.api_version})" for engine in engines)
               if engines else "ninguno")
        )
    except Exception as exc:
        print(f"motores: error: {exc}")

    try:
        providers = pipeline._provider_classes()
        print(
            "proveedores: "
            + ", ".join(
                f"{provider_id}(api {getattr(provider, 'api_version', 1)})"
                for provider_id, provider in sorted(providers.items())
            )
        )
    except Exception as exc:
        print(f"proveedores: error: {exc}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada; devuelve el código de salida."""
    arguments = list(argv) if argv is not None else sys.argv[1:]
    verbose = "--verbose" in arguments
    parser = _build_parser()
    try:
        args = parser.parse_args(arguments)
    except _CliArgumentError as exc:
        print(f"argumentos inválidos: {exc}", file=sys.stderr)
        return 2
    except SystemExit as exc:
        return int(exc.code or 0)

    try:
        return int(args.func(args))
    except LinguaForgeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        if verbose:
            traceback.print_exc()
        return exc.exit_code
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        if verbose:
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
