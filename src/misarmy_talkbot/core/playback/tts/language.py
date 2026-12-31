"""Language used to spell numbers for one TTS request.

Voices with a language (``ms/es-AR-ElenaNeural``) use that language. Multilingual
voices (``ms/en-US-AndrewMultilingualNeural``) have none, so the text language is
detected with fastText ``lid.176.ftz``. Undetected or unsupported results fall
back to the guild locale.
"""

from __future__ import annotations

import os
from functools import lru_cache

import fasttext

from misarmy_talkbot.core.playback.tts.numbers import SUPPORTED_LANGUAGES
from misarmy_talkbot.core.playback.tts.voice_pool import voice_language
from misarmy_talkbot.observability.logger import logger

MODEL_PATH_ENV = 'TTS_LANGID_MODEL'
DEFAULT_MODEL_PATH = 'models/lid.176.ftz'
_MULTILINGUAL = 'multilingual'
# fastText ranks many languages; take the best one that is also supported.
_CANDIDATES = 10


def speech_language(text: str, voice: str, guild_locale: str) -> str:
    if _MULTILINGUAL not in voice.lower():
        return voice_language(voice)
    detected = detect_language(text)
    if detected is not None:
        return detected
    return guild_locale.split('_')[0].lower()


def detect_language(text: str) -> str | None:
    """Best-ranked fastText label that number spelling supports, if any."""
    model = _model()
    flat = ' '.join(text.split())
    if model is None or not flat:
        return None
    # ``FastText.predict`` calls ``np.array(copy=False)``, which NumPy 2 rejects.
    ranked = model.f.predict(flat, _CANDIDATES, 0.0, 'strict')
    for _probability, label in ranked:
        language = label.removeprefix('__label__')
        if language in SUPPORTED_LANGUAGES:
            return language
    return None


@lru_cache(maxsize=1)
def _model() -> fasttext.FastText._FastText | None:
    path = os.environ.get(MODEL_PATH_ENV, DEFAULT_MODEL_PATH)
    try:
        return fasttext.load_model(path)
    except ValueError as exc:
        logger.warning(
            'tts_langid_model_unavailable path=%s error=%s; using guild locale',
            path,
            exc,
        )
        return None
