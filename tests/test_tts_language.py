"""Language choice for number spelling: voice language vs fastText detection."""

from __future__ import annotations

from pathlib import Path

import pytest

from misarmy_talkbot.core.playback.tts import language
from misarmy_talkbot.core.playback.tts.language import (
    MODEL_PATH_ENV,
    speech_language,
)

MODEL = Path(__file__).resolve().parents[1] / 'models' / 'lid.176.ftz'

needs_model = pytest.mark.skipif(
    not MODEL.is_file(), reason='models/lid.176.ftz not downloaded'
)


@pytest.fixture
def model_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(MODEL_PATH_ENV, str(MODEL))
    language._model.cache_clear()


@pytest.fixture
def missing_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(MODEL_PATH_ENV, 'does-not-exist/lid.176.ftz')
    language._model.cache_clear()


def test_fixed_language_voice_ignores_text() -> None:
    assert (
        speech_language('Hello there', 'ms/es-AR-ElenaNeural', 'en_US') == 'es'
    )


@pytest.mark.usefixtures('missing_model')
def test_multilingual_voice_without_model_uses_guild_locale() -> None:
    voice = 'ms/en-US-AndrewMultilingualNeural'
    assert speech_language('hola amigo', voice, 'es_ES') == 'es'


@needs_model
@pytest.mark.usefixtures('model_path')
@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('hola como estas mi amigo, un saludo', 'es'),
        ('this is a short english sentence', 'en'),
    ],
)
def test_multilingual_voice_detects_supported_language(
    text: str, expected: str
) -> None:
    voice = 'ms/en-US-AndrewMultilingualNeural'
    assert speech_language(text, voice, 'fr_FR') == expected


@needs_model
@pytest.mark.usefixtures('model_path')
def test_supported_num2words_language_is_detected() -> None:
    voice = 'ms/en-US-AndrewMultilingualNeural'
    text = 'Mit freundlichen Grüßen aus Berlin'
    assert speech_language(text, voice, 'es_ES') == 'de'


@needs_model
@pytest.mark.usefixtures('model_path')
def test_no_supported_candidate_uses_guild_locale(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(language, 'SUPPORTED_LANGUAGES', frozenset())
    voice = 'ms/en-US-AndrewMultilingualNeural'
    text = 'Mit freundlichen Grüßen aus Berlin'
    assert speech_language(text, voice, 'es_ES') == 'es'
    assert speech_language(text, voice, 'en_GB') == 'en'


@needs_model
@pytest.mark.usefixtures('model_path')
def test_digits_only_text_uses_guild_locale() -> None:
    voice = 'ms/en-US-AndrewMultilingualNeural'
    assert speech_language('123 456', voice, 'en_US') == 'en'
