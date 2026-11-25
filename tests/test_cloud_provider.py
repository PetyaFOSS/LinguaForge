"""Stub cloud con servidor HTTP falso local."""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from typing import Any

import pytest

from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.provider_chain import ProviderChain
from linguaforge.providers.cloud_api_provider import CloudApiProvider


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

    def do_POST(self) -> None:
        state = self.server.state  # type: ignore[attr-defined]
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        payload = json.loads(raw)
        state.requests.append((self.path, payload, dict(self.headers)))
        if state.behavior == "500":
            self._json(500, {"error": "boom"})
            return
        if state.behavior == "sleep":
            time.sleep(0.6)
        if state.behavior == "invalid":
            self.send_response(200)
            body = b"not-json"
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if state.behavior == "missing":
            self._json(200, {})
            return
        text = "Hola" if state.behavior == "destroy" else "Hola " + payload["text"]
        self._json(200, {"translation": text})


@pytest.fixture
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.state = SimpleNamespace(  # type: ignore[attr-defined]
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


def _provider(server, **overrides: Any) -> CloudApiProvider:
    port = server.server_address[1]
    config = {
        "endpoint": f"http://127.0.0.1:{port}/translate",
        "api_key_env": "CLOUD_TEST_KEY",
        "timeout": 1,
    }
    config.update(overrides)
    return CloudApiProvider(config)


def test_endpoint_scheme() -> None:
    with pytest.raises(ValueError, match="http"):
        CloudApiProvider({"endpoint": "file:///tmp", "api_key_env": ""})


def test_is_available_is_offline(server, monkeypatch) -> None:
    provider = _provider(server)
    monkeypatch.delenv("CLOUD_TEST_KEY", raising=False)
    ok, reason = provider.is_available()
    assert ok is False
    assert "CLOUD_TEST_KEY" in reason
    assert server.state.requests == []

    monkeypatch.setenv("CLOUD_TEST_KEY", "value")
    assert provider.is_available() == (True, "")
    assert server.state.requests == []

    assert _provider(server, endpoint="").is_available()[0] is False


def test_request_response_and_key_secrecy(server, monkeypatch, caplog) -> None:
    sentinel = "SENTINEL_CLOUD_KEY_a1b2c3"
    monkeypatch.setenv("CLOUD_TEST_KEY", sentinel)
    caplog.set_level("DEBUG")
    provider = _provider(server)
    result = provider.translate_batch(
        [TranslationUnit("u1", "Hello")], "en", "es"
    )
    assert result[0].text == "Hola Hello"
    path, payload, headers = server.state.requests[-1]
    assert path == "/translate"
    assert payload == {"text": "Hello", "source": "en", "target": "es"}
    assert headers["Authorization"] == f"Bearer {sentinel}"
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


def test_chain_placeholders_and_fallback(server, monkeypatch) -> None:
    monkeypatch.setenv("CLOUD_TEST_KEY", "key")
    provider = _provider(server)
    unit = TranslationUnit("u1", "Hello, {b}[player]{/b}!")
    ProviderChain([provider], order=["cloud"]).translate(
        [unit], "en", "es"
    )
    assert unit.status is UnitStatus.MT
    assert unit.target is not None
    assert "{b}" in unit.target
    assert "[player]" in unit.target
    assert "{/b}" in unit.target

    server.state.behavior = "destroy"
    unit2 = TranslationUnit("u2", "Hello, {b}[player]{/b}!")
    ProviderChain([_provider(server)], order=["cloud"]).translate(
        [unit2], "en", "es"
    )
    assert unit2.status is UnitStatus.MT
    assert unit2.notes == "traducción por segmentos"
    assert unit2.target is not None
    assert "{b}" in unit2.target
    assert "[player]" in unit2.target
    assert "{/b}" in unit2.target
