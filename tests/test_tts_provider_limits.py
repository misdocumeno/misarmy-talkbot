"""Per-request input limits checked before spelling out numbers."""

from __future__ import annotations

from misarmy_talkbot.core.playback.tts.providers.azure_backend import (
    AZURE_MAX_SSML_BYTES,
    AzureTtsProvider,
    _build_ssml,
)
from misarmy_talkbot.core.playback.tts.providers.edge_backend import (
    EdgeTtsProvider,
)
from misarmy_talkbot.core.playback.tts.providers.google_backend import (
    GoogleTtsProvider,
)
from misarmy_talkbot.core.playback.tts.providers.google_cloud_backend import (
    GOOGLE_CLOUD_MAX_REQUEST_BYTES,
    GoogleCloudTtsProvider,
)
from misarmy_talkbot.core.playback.tts.settings import (
    AzureSpeechSettings,
    GoogleCloudTtsSettings,
)

AZURE_VOICE = 'es-AR-ElenaNeural'


def _azure() -> AzureTtsProvider:
    return AzureTtsProvider(AzureSpeechSettings(key='k', region='eastus'))


def _google_cloud() -> GoogleCloudTtsProvider:
    return GoogleCloudTtsProvider(GoogleCloudTtsSettings(api_key='k'))


def test_azure_limit_counts_ssml_envelope() -> None:
    provider = _azure()
    envelope = len(
        _build_ssml('', voice_id=AZURE_VOICE, pitch=1.0, speed=1.0).encode()
    )
    room = AZURE_MAX_SSML_BYTES - envelope

    assert provider.text_fits(
        'a' * room, voice_id=AZURE_VOICE, pitch=1.0, speed=1.0
    )
    assert not provider.text_fits(
        'a' * (room + 1), voice_id=AZURE_VOICE, pitch=1.0, speed=1.0
    )


def test_azure_limit_counts_escaped_text() -> None:
    provider = _azure()
    envelope = len(
        _build_ssml('', voice_id=AZURE_VOICE, pitch=1.0, speed=1.0).encode()
    )
    # '&' escapes to '&amp;' (5 bytes), so this text exceeds the cap.
    ampersands = (AZURE_MAX_SSML_BYTES - envelope) // 5 + 1

    assert not provider.text_fits(
        '&' * ampersands, voice_id=AZURE_VOICE, pitch=1.0, speed=1.0
    )


def test_google_cloud_limit_counts_utf8_bytes() -> None:
    provider = _google_cloud()
    kwargs = {'voice_id': 'es-US-Standard-A', 'pitch': 0.0, 'speed': 1.0}

    # 'é' is two UTF-8 bytes, so 2500 of them is exactly the 5000-byte limit.
    assert provider.text_fits('é' * 2500, **kwargs)
    assert not provider.text_fits('é' * 2501, **kwargs)
    assert GOOGLE_CLOUD_MAX_REQUEST_BYTES == 5_000


def test_gtts_has_no_input_cap() -> None:
    text = 'x' * 100_000
    assert GoogleTtsProvider().text_fits(
        text, voice_id='es-Spanish', pitch=1.0, speed=1.0
    )


def test_edge_has_no_input_cap() -> None:
    text = 'x' * 100_000
    assert EdgeTtsProvider().text_fits(
        text, voice_id=AZURE_VOICE, pitch=1.0, speed=1.0
    )
