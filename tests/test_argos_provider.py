"""Proveedor Argos: import perezoso, disponibilidad y traducción real."""

from __future__ import annotations

import importlib
import socket
import sys

import pytest

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.providers import argos_provider
from linguaforge.providers.argos_provider import ArgosProvider

INSTALL_MESSAGE = (
    "argostranslate no instalado; ejecuta: pip install 'linguaforge[argos]'"
)


def _unit(unit_id: str, source: str) -> TranslationUnit:
    return TranslationUnit(id=unit_id, source=source)


@pytest.fixture(autouse=True)
def _clear_model_cache() -> None:
    argos_provider._MODEL_CACHE.clear()
    yield
    argos_provider._MODEL_CACHE.clear()


def test_import_is_lazy(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in list(sys.modules):
        if name == "argostranslate" or name.startswith("argostranslate."):
            monkeypatch.delitem(sys.modules, name, raising=False)
    monkeypatch.delitem(
        sys.modules,
        "linguaforge.providers.argos_provider",
        raising=False,
    )

    module = importlib.import_module("linguaforge.providers.argos_provider")

    assert module is not None
    assert "argostranslate" not in sys.modules


def test_is_available_without_argostranslate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unavailable() -> None:
        raise ImportError("argostranslate ausente")

    monkeypatch.setattr(argos_provider, "_import_package", unavailable)
    assert ArgosProvider({}).is_available() == (False, INSTALL_MESSAGE)


def test_is_available_without_language_package(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakePackage:
        @staticmethod
        def get_installed_packages() -> list[object]:
            return []

    monkeypatch.setattr(
        argos_provider,
        "_import_package",
        lambda: FakePackage(),
    )
    provider = ArgosProvider({"src_lang": "en", "tgt_lang": "es"})
    assert provider.is_available() == (
        False,
        "paquete en→es no instalado; ejecuta: "
        "linguaforge models install argos --src en --tgt es",
    )


@pytest.mark.argos
def test_real_availability_and_translation() -> None:
    provider = ArgosProvider({"src_lang": "en", "tgt_lang": "es"})
    assert provider.is_available() == (True, "")
    assert provider.supports("en", "es") is True

    results = provider.translate_batch([_unit("u1", "Hello")], "en", "es")

    assert len(results) == 1
    assert results[0].error is None
    assert results[0].text
    assert results[0].text.strip()
    assert results[0].status is UnitStatus.MT
    assert results[0].final is True


@pytest.mark.argos
def test_translation_does_not_use_network(monkeypatch: pytest.MonkeyPatch) -> None:
    from argostranslate import translate as argos_translate

    argos_translate.get_installed_languages.cache_clear()
    argos_provider._MODEL_CACHE.clear()

    def deny_connection(*args: object, **kwargs: object) -> None:
        raise OSError("translate_batch intentó usar la red")

    monkeypatch.setattr(socket.socket, "connect", deny_connection)
    monkeypatch.setattr(socket, "getaddrinfo", deny_connection)
    provider = ArgosProvider({"src_lang": "en", "tgt_lang": "es"})

    results = provider.translate_batch([_unit("u1", "Hello")], "en", "es")

    assert results[0].text
    assert results[0].error is None


@pytest.mark.argos
def test_model_is_loaded_once(monkeypatch: pytest.MonkeyPatch) -> None:
    argos_provider._MODEL_CACHE.clear()
    calls: list[tuple[str, str]] = []

    class FakeTranslation:
        def translate(self, text: str) -> str:
            return f"ES:{text}"

    class FakeTranslate:
        @staticmethod
        def get_translation_from_codes(src: str, tgt: str) -> FakeTranslation:
            calls.append((src, tgt))
            return FakeTranslation()

    monkeypatch.setattr(
        argos_provider,
        "_import_translate",
        lambda: FakeTranslate(),
    )
    provider = ArgosProvider({"src_lang": "en", "tgt_lang": "es"})

    provider.translate_batch([_unit("u1", "Hello")], "en", "es")
    provider.translate_batch([_unit("u2", "Bye")], "en", "es")

    assert calls == [("en", "es")]
