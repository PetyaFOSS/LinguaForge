"""Proveedor Ollama con servidor HTTP falso local, sin red real."""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from typing import Any

import pytest

from linguaforge.core import placeholders as ph
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.provider_chain import ProviderChain
from linguaforge.providers.ollama_provider import OllamaProvider


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass

    def _json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        state = self.server.state  # type: ignore[attr-defined]
        if self.path == "/api/tags":
            self._json(200, {"models": state.models})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        state = self.server.state  # type: ignore[attr-defined]
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        payload = json.loads(raw)
        state.requests.append((self.path, payload))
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
        if state.behavior == "empty":
            self._json(200, {"message": {"role": "assistant", "content": ""}})
            return
        if state.behavior == "missing":
            self._json(200, {})
            return
        if state.behavior == "quote":
            self._json(
                200,
                {"message": {"role": "assistant", "content": '"Hola"'}},
            )
            return
        if state.behavior == "destroy":
            self._json(
                200,
                {"message": {"role": "assistant", "content": "Hola"}},
            )
            return

        user = payload["messages"][-1]["content"]
        text = user.split("Text to translate:\n", 1)[-1]
        self._json(
            200,
            {"message": {"role": "assistant", "content": "Hola " + text}},
        )


@pytest.fixture
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.state = SimpleNamespace(  # type: ignore[attr-defined]
        models=[{"name": "test-model"}],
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


def _provider(server, **overrides: Any) -> OllamaProvider:
    port = server.server_address[1]
    config = {
        "host": f"http://127.0.0.1:{port}",
        "model": "test-model",
        "temperature": 0.1,
        "timeout": 2,
    }
    config.update(overrides)
    return OllamaProvider(config)


def _unit(source: str = "Hello", **kwargs: Any) -> TranslationUnit:
    unit_id = kwargs.pop("unit_id", "u1")
    return TranslationUnit(id=unit_id, source=source, **kwargs)


def test_host_scheme_is_validated() -> None:
    with pytest.raises(ValueError, match="http"):
        OllamaProvider({"host": "file:///tmp", "model": "x"})


def test_is_available_requires_model(server) -> None:
    provider = _provider(server, model="")
    ok, reason = provider.is_available()
    assert ok is False
    assert "ollama pull" in reason


def test_is_available_server_down() -> None:
    provider = OllamaProvider(
        {"host": "http://127.0.0.1:1", "model": "test-model", "timeout": 1}
    )
    ok, reason = provider.is_available()
    assert ok is False
    assert "ollama serve" in reason


def test_is_available_model_missing_and_present(server) -> None:
    server.state.models = [{"name": "other"}]
    provider = _provider(server)
    ok, reason = provider.is_available()
    assert ok is False
    assert "ollama pull test-model" in reason

    server.state.models = [{"name": "test-model:latest"}]
    assert provider.is_available() == (True, "")


def test_request_payload_and_context(server) -> None:
    provider = _provider(server)
    unit = _unit(
        "Hello, XPH0X!",
        context_prev="Previous sentence.",
        speaker="Alex",
    )

    result = provider.translate_batch([unit], "en", "es")

    assert result[0].status is UnitStatus.MT
    assert result[0].confidence == 0.6
    assert result[0].final is True
    path, payload = server.state.requests[-1]
    assert path == "/api/chat"
    assert payload["model"] == "test-model"
    assert payload["stream"] is False
    assert payload["options"]["temperature"] == 0.1
    user = payload["messages"][-1]["content"]
    assert "Previous sentence." in user
    assert "Alex" in user
    assert "Hello, XPH0X!" in user
    assert payload["messages"][0]["role"] == "system"
    assert "XPH0X" in payload["messages"][0]["content"]


def test_response_cleanup_quotes() -> None:
    provider = OllamaProvider({"model": "x"})
    assert provider._clean_response('"Hola"', "Hello") == "Hola"
    assert provider._clean_response('"Hola"', '"Hello"') == '"Hola"'


@pytest.mark.parametrize("behavior", ["empty", "invalid", "missing", "500"])
def test_bad_responses_are_per_unit_errors(server, behavior: str) -> None:
    server.state.behavior = behavior
    provider = _provider(server)
    result = provider.translate_batch([_unit()], "en", "es")
    assert result[0].text is None
    assert result[0].confidence == 0.0
    assert result[0].error


def test_timeout_is_per_unit_error(server) -> None:
    server.state.behavior = "sleep"
    provider = _provider(server, timeout=0.1)
    result = provider.translate_batch([_unit()], "en", "es")
    assert result[0].text is None
    assert result[0].error


def test_chain_preserves_placeholders(server) -> None:
    provider = _provider(server)
    chain = ProviderChain([provider], order=["ollama"])
    unit = _unit("Hello, {b}[player]{/b}!")

    chain.translate([unit], "en", "es")

    assert unit.status is UnitStatus.MT
    assert unit.target is not None
    assert "{b}" in unit.target
    assert "[player]" in unit.target
    assert "{/b}" in unit.target
    assert not ph.has_stray_chars(
        ph.mask(unit.source)[0],
        ph.mask(unit.target)[0],
    )


def test_chain_segment_fallback_when_provider_destroys_token(server) -> None:
    server.state.behavior = "destroy"
    provider = _provider(server)
    chain = ProviderChain([provider], order=["ollama"])
    unit = _unit("Hello, {b}[player]{/b}!")

    chain.translate([unit], "en", "es")

    assert unit.status is UnitStatus.MT
    assert unit.notes == "traducción por segmentos"
    assert unit.target is not None
    assert "{b}" in unit.target
    assert "[player]" in unit.target
    assert "{/b}" in unit.target


def test_max_workers_one_and_four_match(server) -> None:
    def run(workers: int) -> list[tuple[str, UnitStatus, str | None]]:
        provider = _provider(server)
        chain = ProviderChain(
            [provider],
            order=["ollama"],
            max_workers=workers,
            batch_size=100,
        )
        units = [_unit(f"Hello {index}", unit_id=f"u{index}") for index in range(20)]
        chain.translate(units, "en", "es")
        return [(unit.target or "", unit.status, unit.provider) for unit in units]

    assert run(1) == run(4)


def test_info_logs_do_not_contain_unit_text(server, caplog) -> None:
    caplog.set_level("INFO")
    provider = _provider(server)
    secret = "THE_SECRET_UNIT_TEXT"
    provider.translate_batch([_unit(secret)], "en", "es")
    assert secret not in caplog.text
