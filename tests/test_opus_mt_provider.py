"""Pruebas del proveedor OPUS-MT (falsos y reales)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from linguaforge.core.errors import ConfigError
from linguaforge.core.models import TranslationUnit, UnitStatus
from linguaforge.core.provider_chain import ProviderChain
from linguaforge.providers import opus_mt_provider
from linguaforge.providers.opus_mt_provider import OpusMtProvider


class FakeHypothesis:
    def __init__(self, tokens: list[str]) -> None:
        self.hypotheses = [list(tokens)]


class FakeTranslator:
    def __init__(self, model_path: str, **kwargs: object) -> None:
        self.model_path = model_path
        self.kwargs = kwargs
        self.calls: list[tuple[list[list[str]], dict[str, object]]] = []
        self.behavior = "echo"

    def translate_batch(
        self,
        source: list[list[str]],
        **kwargs: object,
    ) -> list[FakeHypothesis]:
        self.calls.append(([list(tokens) for tokens in source], dict(kwargs)))
        if self.behavior == "raise":
            raise RuntimeError("fallo simulado")
        results = []
        for tokens in source:
            output = list(tokens)
            if self.behavior == "destroy":
                output = [token for token in output if "XPH" not in token]
            results.append(FakeHypothesis(output))
        return results


class FakeSentencePiece:
    def __init__(self, model_file: str | None = None) -> None:
        self.model_file = model_file

    def encode(self, text: str, out_type: object = str) -> list[str]:
        _ = out_type
        return text.split()

    def decode(self, tokens: list[str]) -> str:
        return " ".join(tokens)


class FakeSentencePieceModule:
    def __init__(self) -> None:
        self.processors: list[FakeSentencePiece] = []

    def SentencePieceProcessor(self, **kwargs: object) -> FakeSentencePiece:
        processor = FakeSentencePiece(**kwargs)  # type: ignore[arg-type]
        self.processors.append(processor)
        return processor


class FakeCTranslate2Module:
    def __init__(self) -> None:
        self.instances: list[FakeTranslator] = []

    def Translator(self, model_path: str, **kwargs: object) -> FakeTranslator:
        translator = FakeTranslator(model_path, **kwargs)
        self.instances.append(translator)
        return translator


@pytest.fixture(autouse=True)
def _clear_model_cache():
    opus_mt_provider._MODEL_CACHE.clear()
    yield
    opus_mt_provider._MODEL_CACHE.clear()


@pytest.fixture
def fake_modules(monkeypatch: pytest.MonkeyPatch):
    ct2 = FakeCTranslate2Module()
    spm = FakeSentencePieceModule()
    monkeypatch.setattr(opus_mt_provider, "_import_ctranslate2", lambda: ct2)
    monkeypatch.setattr(opus_mt_provider, "_import_sentencepiece", lambda: spm)
    return ct2, spm


@pytest.fixture
def model_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "model"
    directory.mkdir()
    for name in ("model.bin", "source.spm", "target.spm"):
        (directory / name).write_bytes(b"fake")
    (directory / "shared_vocabulary.json").write_text("{}", encoding="utf-8")
    (directory / "config.json").write_text(
        '{"add_source_eos": false}', encoding="utf-8"
    )
    return directory


def _provider(model_dir: Path, **config: object) -> OpusMtProvider:
    return OpusMtProvider({"model_dir": str(model_dir), **config})


def test_is_available_missing_extra(
    monkeypatch: pytest.MonkeyPatch, model_dir: Path
) -> None:
    def fail() -> None:
        raise ImportError("sin extra")

    monkeypatch.setattr(opus_mt_provider, "_import_ctranslate2", fail)
    available, reason = _provider(model_dir).is_available()
    assert available is False
    assert "linguaforge[opus]" in reason


def test_is_available_missing_model(
    tmp_path: Path, fake_modules
) -> None:
    _ = fake_modules
    available, reason = _provider(tmp_path / "no-existe").is_available()
    assert available is False
    assert "scripts/install_models.sh --model base" in reason


def test_is_available_incomplete_model(model_dir: Path, fake_modules) -> None:
    _ = fake_modules
    (model_dir / "target.spm").unlink()
    available, reason = _provider(model_dir).is_available()
    assert available is False
    assert "target.spm" in reason
    assert "install_models.sh" in reason


def test_is_available_ok(model_dir: Path, fake_modules) -> None:
    _ = fake_modules
    available, reason = _provider(model_dir).is_available()
    assert available is True
    assert reason == ""


def test_translate_with_target_token(
    model_dir: Path, fake_modules
) -> None:
    ct2, _ = fake_modules
    (model_dir / "model_info.json").write_text(
        json.dumps({"target_token": ">>es<<"}), encoding="utf-8"
    )
    provider = _provider(model_dir)
    results = provider.translate_batch(
        [TranslationUnit(id="u1", source="Hello world")], "en", "es"
    )
    assert len(results) == 1
    result = results[0]
    assert result.status is UnitStatus.MT
    assert result.final is True
    assert result.confidence == 0.5
    assert result.text
    assert ct2.instances[0].calls[0][0] == [
        [">>es<<", "Hello", "world", "</s>"]
    ]
    assert ct2.instances[0].calls[0][1]["beam_size"] == 4
    assert ct2.instances[0].calls[0][1]["max_batch_size"] == 32


@pytest.mark.parametrize("token", [None, ""])
def test_translate_without_target_token(
    model_dir: Path, fake_modules, token: str | None
) -> None:
    ct2, _ = fake_modules
    (model_dir / "model_info.json").write_text(
        json.dumps({"target_token": token}), encoding="utf-8"
    )
    provider = _provider(model_dir)
    provider.translate_batch(
        [TranslationUnit(id="u1", source="Hello world")], "en", "es"
    )
    assert ct2.instances[0].calls[0][0] == [["Hello", "world", "</s>"]]


def test_translate_error_per_unit(model_dir: Path, fake_modules) -> None:
    ct2, _ = fake_modules
    provider = _provider(model_dir)
    provider._load()
    ct2.instances[0].behavior = "raise"
    results = provider.translate_batch(
        [
            TranslationUnit(id="u1", source="Hello"),
            TranslationUnit(id="u2", source="Bye"),
        ],
        "en",
        "es",
    )
    assert len(results) == 2
    assert all(result.text is None for result in results)
    assert all(result.error for result in results)


def test_variant_auto_selects_model_by_pair(model_dir: Path) -> None:
    assert _provider(model_dir).variant == "base"
    assert OpusMtProvider(
        {"model_dir": str(model_dir)}, src_lang="ru", tgt_lang="es"
    ).variant == "ru"
    assert OpusMtProvider(
        {"model_dir": str(model_dir)}, src_lang="en", tgt_lang="fr"
    ).variant == "base"
    assert OpusMtProvider(
        {"model_dir": str(model_dir), "variant": "big"},
        src_lang="ru",
        tgt_lang="es",
    ).variant == "ru"
    assert OpusMtProvider(
        {"model_dir": str(model_dir), "variant": "base"},
        src_lang="ru",
        tgt_lang="es",
    ).variant == "ru"


def test_supports_model_pairs(model_dir: Path) -> None:
    en_es = _provider(model_dir)
    assert en_es.supports("en", "es") is True
    assert en_es.supports("ru", "es") is False
    ru_es = _provider(model_dir, variant="ru")
    assert ru_es.supports("ru", "es") is True
    assert ru_es.supports("en", "es") is False


def test_translate_ru_es_uses_ru_model(
    model_dir: Path, fake_modules
) -> None:
    ct2, _ = fake_modules
    provider = OpusMtProvider(
        {"model_dir": str(model_dir)}, src_lang="ru", tgt_lang="es"
    )
    results = provider.translate_batch(
        [TranslationUnit(id="u1", source="Привет мир")], "ru", "es"
    )
    assert len(results) == 1
    assert results[0].error is None
    assert results[0].text
    assert ct2.instances[0].model_path == str(model_dir)


def test_translate_rejects_wrong_pair_for_variant(
    model_dir: Path, fake_modules
) -> None:
    _ = fake_modules
    provider = _provider(model_dir, variant="ru")
    results = provider.translate_batch(
        [TranslationUnit(id="u1", source="Hello")], "en", "es"
    )
    assert len(results) == 1
    assert results[0].text is None
    assert "ru→es" in (results[0].error or "")


@pytest.mark.parametrize(
    ("config", "key"),
    [
        ({"variant": "mediano"}, "variant"),
        ({"variant": "auto"}, None),
        ({"beam_size": 0}, "beam_size"),
        ({"max_batch_size": 0}, "max_batch_size"),
        ({"intra_threads": -1}, "intra_threads"),
        ({"compute_type": ""}, "compute_type"),
        ({"model_dir": 5}, "model_dir"),
    ],
)
def test_config_validation(
    config: dict[str, object], key: str | None, model_dir: Path
) -> None:
    if key is None:
        assert _provider(model_dir, **config).variant == "base"
        return
    with pytest.raises(ConfigError, match=rf"providers\.opus_mt\.{key}"):
        OpusMtProvider(config)


def test_chain_preserves_placeholders(
    model_dir: Path, fake_modules
) -> None:
    _ = fake_modules
    provider = _provider(model_dir)
    chain = ProviderChain([provider], order=["opus_mt"], batch_size=32)
    unit = TranslationUnit(id="u1", source="Hello, {b}[player]{/b}!")
    result = chain.translate([unit], "en", "es")[0]
    assert unit.status is not UnitStatus.ERROR
    assert "{b}" in (result.target or "")
    assert "[player]" in (result.target or "")
    assert "{/b}" in (result.target or "")


def test_chain_segment_fallback(
    model_dir: Path, fake_modules
) -> None:
    ct2, _ = fake_modules
    provider = _provider(model_dir)
    provider._load()
    ct2.instances[0].behavior = "destroy"
    chain = ProviderChain([provider], order=["opus_mt"], batch_size=32)
    unit = TranslationUnit(id="u1", source="Hello, {b}[player]{/b}!")
    result = chain.translate([unit], "en", "es")[0]
    assert unit.status is not UnitStatus.ERROR
    assert "{b}" in (result.target or "")
    assert "[player]" in (result.target or "")
    assert "{/b}" in (result.target or "")
    assert unit.notes == "traducción por segmentos"


@pytest.mark.opus
def test_real_opus_base_twenty_sentences() -> None:
    provider = OpusMtProvider({"variant": "base"})
    available, reason = provider.is_available()
    if not available:
        pytest.skip(reason)
    sentences = [
        "Good morning.",
        "The cat sleeps.",
        "I am hungry.",
        "Where is the station?",
        "She reads a book.",
        "We are late.",
        "He works in a city.",
        "The door is open.",
        "See you tomorrow.",
        "This is my house.",
        "The water is cold.",
        "They are friends.",
        "Turn on the light.",
        "I need help.",
        "The train is fast.",
        "She has a dog.",
        "Please sit down.",
        "The food is ready.",
        "He is very tired.",
        "Open the window.",
    ]
    units = [
        TranslationUnit(id=f"r{index}", source=sentence)
        for index, sentence in enumerate(sentences)
    ]
    provider.translate_batch(
        [TranslationUnit(id="warmup", source="Hello.")], "en", "es"
    )
    started = time.perf_counter()
    results = provider.translate_batch(units, "en", "es")
    elapsed = time.perf_counter() - started
    assert len(results) == len(sentences)
    for index, result in enumerate(results):
        assert result.error is None
        assert result.text
        assert result.text.strip() != sentences[index].strip()
        assert result.status is UnitStatus.MT
    print(
        f"OPUS_MT_REAL total={elapsed:.4f}s "
        f"avg_per_sentence={elapsed / len(sentences):.4f}s"
    )


@pytest.mark.opus
def test_real_opus_ru_es_ten_sentences() -> None:
    provider = OpusMtProvider({}, src_lang="ru", tgt_lang="es")
    available, reason = provider.is_available()
    if not available:
        pytest.skip(reason)
    sentences = [
        "Доброе утро.",
        "Кот спит.",
        "Я голоден.",
        "Где станция?",
        "Она читает книгу.",
        "Мы опаздываем.",
        "Он работает в городе.",
        "Дверь открыта.",
        "До завтра.",
        "Это мой дом.",
    ]
    units = [
        TranslationUnit(id=f"ru{index}", source=sentence)
        for index, sentence in enumerate(sentences)
    ]
    provider.translate_batch(
        [TranslationUnit(id="warmup", source="Привет.")], "ru", "es"
    )
    started = time.perf_counter()
    results = provider.translate_batch(units, "ru", "es")
    elapsed = time.perf_counter() - started
    assert len(results) == len(sentences)
    for index, result in enumerate(results):
        assert result.error is None
        assert result.text
        assert result.text.strip() != sentences[index].strip()
        assert result.status is UnitStatus.MT
    print(
        f"OPUS_MT_RU_REAL total={elapsed:.4f}s "
        f"avg_per_sentence={elapsed / len(sentences):.4f}s"
    )


def test_long_unit_is_isolated_and_marked_pending(
    model_dir: Path, fake_modules
) -> None:
    ct2, _ = fake_modules
    provider = _provider(model_dir)
    long_unit = TranslationUnit(id="long", source="word " * 600)
    normal = TranslationUnit(id="normal", source="Hello world")
    results = provider.translate_batch([long_unit, normal], "en", "es")
    by_id = {result.unit_id: result for result in results}
    assert by_id["long"].text is None
    assert "demasiado larga" in (by_id["long"].error or "")
    assert "demasiado larga" in (long_unit.notes or "")
    assert by_id["normal"].text
    assert len(ct2.instances[0].calls) == 1
    assert ct2.instances[0].calls[0][0] == [["Hello", "world", "</s>"]]
