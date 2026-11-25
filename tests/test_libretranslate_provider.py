"""LibreTranslate con servidor HTTP falso local."""

from __future__ import annotations

import json
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from typing import Any

import pytest

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.provider_chain import ProviderChain
from linguaforge.providers.libretranslate_provider import LibreTranslateProvider


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass

    def _json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        state = self.server.state  # type: ignore[attr-defined]
        if self.path == "/languages":
            self._json(200, state.languages)
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        state = self.server.state  # type: ignore[attr-defined]
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        form = {key: values[0] for key, values in urllib.parse.parse_qs(body).items()}
        state.requests.append((self.path, form))
        if state.behavior == "500":
            self._json(500, {"error": "boom"})
            return
        if state.behavior == "sleep":
            time.sleep(0.6)
        if state.behavior == "invalid":
            self.send_response(200)
            raw = b"not-json"
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return
        if state.behavior == "missing":
            self._json(200, {})
            return
        text = "Hola" if state.behavior == "destroy" else "Hola " + form["q"]
        self._json(200, {"translatedText": text})


@pytest.fixture
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.state = SimpleNamespace(  # type: ignore[attr-defined]
        languages=[{"code": "en"}, {"code": "es"}],
        behavior="normal",
        requests=[],
    )
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield httpd
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def _provider(server, **overrides: Any) -> LibreTranslateProvider:
    port = server.server_address[1]
    config = {
        "host": f"http://127.0.0.1:{port}",
        "api_key_env": "LT_TEST_KEY",
        "timeout": 1,
    }
    config.update(overrides)
    return LibreTranslateProvider(config)


def test_host_scheme() -> None:
    with pytest.raises(ValueError, match="http"):
        LibreTranslateProvider({"host": "file:///tmp", "api_key_env": ""})


def test_availability(server, monkeypatch) -> None:
    provider = _provider(server)
    assert provider.is_available() == (True, "")

    server.state.languages = [{"code": "en"}]
    ok, reason = provider.is_available()
    assert ok is False
    assert "no soportado" in reason

    down = LibreTranslateProvider(
        {"host": "http://127.0.0.1:1", "api_key_env": "", "timeout": 1}
    )
    ok, reason = down.is_available()
    assert ok is False
    assert "no responde" in reason


def test_request_fields_and_key_secrecy(server, monkeypatch, caplog) -> None:
    sentinel = "SENTINEL_LT_KEY_9f8e7d"
    monkeypatch.setenv("LT_TEST_KEY", sentinel)
    caplog.set_level("DEBUG")
    provider = _provider(server)
    result = provider.translate_batch(
        [TranslationUnit("u1", "Hello")], "en", "es"
    )
    assert result[0].text == "Hola Hello"
    path, form = server.state.requests[-1]
    assert path == "/translate"
    assert form == {
        "q": "Hello",
        "source": "en",
        "target": "es",
        "format": "text",
        "api_key": sentinel,
    }
    assert sentinel not in repr(provider)
    assert sentinel not in caplog.text


@pytest.mark.parametrize("behavior", ["invalid", "missing", "500"])
def test_bad_responses(server, behavior: str) -> None:
    server.state.behavior = behavior
    result = _provider(server).translate_batch(
        [TranslationUnit("u1", "Hello")], "en", "es"
    )
    assert result[0].text is None
    assert result[0].error


def test_timeout(server) -> None:
    server.state.behavior = "sleep"
    result = _provider(server, timeout=0.1).translate_batch(
        [TranslationUnit("u1", "Hello")], "en", "es"
    )
    assert result[0].text is None
    assert result[0].error


def test_chain_placeholders_and_fallback(server) -> None:
    provider = _provider(server)
    unit = TranslationUnit("u1", "Hello, {b}[player]{/b}!")
    ProviderChain([provider], order=["libretranslate"]).translate(
        [unit], "en", "es"
    )
    assert unit.status is UnitStatus.MT
    assert unit.target is not None
    assert "{b}" in unit.target
    assert "[player]" in unit.target
    assert "{/b}" in unit.target

    server.state.behavior = "destroy"
    unit2 = TranslationUnit("u2", "Hello, {b}[player]{/b}!")
    ProviderChain([_provider(server)], order=["libretranslate"]).translate(
        [unit2], "en", "es"
    )
    assert unit2.status is UnitStatus.MT
    assert unit2.notes == "traducción por segmentos"
    assert unit2.target is not None
    assert "{b}" in unit2.target
    assert "[player]" in unit2.target
    assert "{/b}" in unit2.target
