"""Apertium con un ejecutable falso; sin binario real."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from linguaforge.core.models import ProviderResult, TranslationUnit, UnitStatus
from linguaforge.core.provider_chain import ProviderChain
from linguaforge.providers.apertium_provider import ApertiumProvider

pytestmark = pytest.mark.skipif(
    sys.platform == "win32",
    reason="el doble usa un ejecutable POSIX",
)

FAKE = r'''#!/usr/bin/env python3
import os
import sys
import time

if "-l" in sys.argv[1:]:
    print("eng-spa")
    print("spa-eng")
    sys.exit(0)

behavior = os.environ.get("FAKE_APERTIUM", "normal")
if behavior == "fail":
    print("boom", file=sys.stderr)
    sys.exit(2)
if behavior == "timeout":
    time.sleep(0.8)
text = sys.stdin.read()
if behavior == "star":
    print("* " + text)
elif behavior == "destroy":
    print("Hola")
else:
    print("ES:" + text)
'''


def _fake(tmp_path: Path, monkeypatch) -> Path:
    binary = tmp_path / "bin" / "apertium"
    binary.parent.mkdir(parents=True, exist_ok=True)
    binary.write_text(FAKE, encoding="utf-8")
    binary.chmod(0o755)
    monkeypatch.setattr(
        "linguaforge.providers.apertium_provider.shutil.which",
        lambda name: str(binary),
    )
    monkeypatch.delenv("FAKE_APERTIUM", raising=False)
    return binary


def _provider(**config) -> ApertiumProvider:
    return ApertiumProvider(
        {"src_lang": "en", "tgt_lang": "es", "timeout": 1, **config}
    )


def test_availability_cases(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(
        "linguaforge.providers.apertium_provider.shutil.which",
        lambda name: None,
    )
    ok, reason = _provider().is_available()
    assert ok is False
    assert "apertium" in reason

    binary = _fake(tmp_path, monkeypatch)
    binary.write_text(
        binary.read_text(encoding="utf-8").replace(
            '    print("eng-spa")\n',
            '    print("spa-fra")\n',
        ),
        encoding="utf-8",
    )
    ok, reason = _provider().is_available()
    assert ok is False
    assert "eng-spa" in reason

    _fake(tmp_path, monkeypatch)
    assert _provider().is_available() == (True, "")
    assert _provider().supports("en", "es") is True
    assert _provider().supports("en", "fr") is False


def test_translation_and_rejects_star(tmp_path: Path, monkeypatch) -> None:
    _fake(tmp_path, monkeypatch)
    provider = _provider()
    result = provider.translate_batch([TranslationUnit("u1", "Hello")], "en", "es")
    assert result[0].text == "ES:Hello"
    assert result[0].confidence == 0.45
    assert result[0].status is UnitStatus.MT
    assert result[0].final is True

    source_star = TranslationUnit("u2", "*sigh*")
    result = provider.translate_batch([source_star], "en", "es")
    assert result[0].text == "ES:*sigh*"
    assert result[0].error is None

    monkeypatch.setenv("FAKE_APERTIUM", "star")
    result = provider.translate_batch([TranslationUnit("u1", "Hello")], "en", "es")
    assert result[0].text is None
    assert result[0].error
    assert "*" not in (result[0].text or "")


def test_errors_and_timeout(tmp_path: Path, monkeypatch) -> None:
    _fake(tmp_path, monkeypatch)
    provider = _provider()
    monkeypatch.setenv("FAKE_APERTIUM", "fail")
    result = provider.translate_batch([TranslationUnit("u1", "Hello")], "en", "es")
    assert result[0].text is None
    assert result[0].error

    monkeypatch.setenv("FAKE_APERTIUM", "timeout")
    provider = _provider(timeout=0.1)
    result = provider.translate_batch([TranslationUnit("u1", "Hello")], "en", "es")
    assert result[0].text is None
    assert result[0].error


def test_subprocess_uses_list_and_shell_false(tmp_path: Path, monkeypatch) -> None:
    binary = _fake(tmp_path, monkeypatch)
    captured = {}

    def fake_run(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(command, 0, "ES:Hello", "")

    monkeypatch.setattr(
        "linguaforge.providers.apertium_provider.subprocess.run",
        fake_run,
    )
    result = _provider().translate_batch(
        [TranslationUnit("u1", "Hello")], "en", "es"
    )
    assert result[0].text == "ES:Hello"
    assert captured["command"] == [str(binary), "-u", "eng-spa"]
    assert captured["kwargs"]["shell"] is False
    assert captured["kwargs"]["input"] == "Hello"


def test_chain_never_leaves_apertium_marker_in_target(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _fake(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_APERTIUM", "star")
    unit = TranslationUnit("u1", "Hello, {b}[player]{/b}!")
    ProviderChain([_provider()], order=["apertium"]).translate(
        [unit], "en", "es"
    )
    assert unit.target is None or "*" not in unit.target
    assert "*" not in (unit.target or "")


def test_chain_preserves_placeholders_and_fallback(
    tmp_path: Path,
    monkeypatch,
) -> None:
    _fake(tmp_path, monkeypatch)
    provider = _provider()
    chain = ProviderChain([provider], order=["apertium"])
    unit = TranslationUnit("u1", "Hello, {b}[player]{/b}!")
    chain.translate([unit], "en", "es")
    assert unit.status is UnitStatus.MT
    assert unit.target is not None
    assert "{b}" in unit.target
    assert "[player]" in unit.target
    assert "{/b}" in unit.target

    monkeypatch.setenv("FAKE_APERTIUM", "destroy")
    unit2 = TranslationUnit("u2", "Hello, {b}[player]{/b}!")
    ProviderChain([_provider()], order=["apertium"]).translate(
        [unit2], "en", "es"
    )
    assert unit2.status is UnitStatus.MT
    assert unit2.notes == "traducción por segmentos"
    assert unit2.target is not None
    assert "{b}" in unit2.target
    assert "[player]" in unit2.target
    assert "{/b}" in unit2.target
