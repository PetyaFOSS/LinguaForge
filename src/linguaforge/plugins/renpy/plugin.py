"""Plugin de motor Ren'Py."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from linguaforge.core.errors import SdkNotFoundError
from linguaforge.core.models import (
    DetectionResult,
    ExtractionResult,
    InjectionReport,
    TranslationUnit,
)
from linguaforge.engines.base import EnginePlugin
from linguaforge.plugins.renpy.detector import RenpyDetector
from linguaforge.plugins.renpy.extractor import extract as extract_impl
from linguaforge.plugins.renpy.injector import inject as inject_impl
from linguaforge.plugins.renpy.sdk import (
    detect_game_engine_version,
    get_version,
    locate_sdk,
    version_text,
)


class RenpyPlugin(EnginePlugin):
    """Motor Ren'Py: detección, extracción e inyección."""

    id = "renpy"
    name = "Ren'Py"
    version = "0.1.0"
    api_version = 1

    def __init__(self) -> None:
        self.detector = RenpyDetector()

    def detect(self, path: Path) -> DetectionResult:
        return self.detector.detect(path)

    def extract(
        self,
        path: Path,
        workspace: Path,
        opts: Mapping[str, Any],
    ) -> ExtractionResult:
        return extract_impl(path, workspace, opts)

    def inject(
        self,
        path: Path,
        units: Sequence[TranslationUnit],
        workspace: Path,
        opts: Mapping[str, Any],
    ) -> InjectionReport:
        return inject_impl(path, units, workspace, opts)

    def validate_environment(self) -> list[str]:
        try:
            sdk = locate_sdk()
        except SdkNotFoundError as exc:
            return [str(exc)]

        problems: list[str] = []
        game_path = os.environ.get("LINGUAFORGE_TEST_GAME", "").strip()
        if game_path:
            engine_version = detect_game_engine_version(Path(game_path))
            sdk_version = get_version(sdk)
            if (
                engine_version is not None
                and sdk_version is not None
                and sdk_version < engine_version
            ):
                problems.append(
                    f"SDK {version_text(sdk_version)} < motor del juego "
                    f"{version_text(engine_version)}; la extracción puede fallar"
                )
        return problems
