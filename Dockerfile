# Dev: Poetry. Prod image: in-project venv from Poetry, run with plain python (no Poetry at runtime).
FROM python:3.12-slim-bookworm AS builder

RUN pip install --no-cache-dir poetry==2.2.1

WORKDIR /app
COPY pyproject.toml poetry.lock ./
COPY src ./src

RUN poetry config virtualenvs.in-project true \
    && poetry install --only main --no-root --no-interaction

FROM python:3.12-slim-bookworm

# ffmpeg: gTTS prosody post-process. ca-certificates: Azure Speech SDK TLS.
# Lavalink (separate container) decodes/transmits audio to Discord.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg gettext ca-certificates \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -m bot

WORKDIR /home/bot

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/home/bot/src
ENV PATH=/home/bot/.venv/bin:$PATH

COPY --from=builder /app/.venv /home/bot/.venv
COPY --from=builder /app/src/misarmy_talkbot /home/bot/src/misarmy_talkbot

# fastText language ID for multilingual voices (TTS_LANGID_MODEL default: models/lid.176.ftz).
ADD --checksum=sha256:8f3472cfe8738a7b6099e8e999c3cbfae0dcd15696aac7d7738a8039db603e83 \
    https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.ftz /home/bot/models/lid.176.ftz

RUN chown -R bot:bot /home/bot

USER bot

# Owned by bot so a new named config volume inherits uid 1000 on first mount.
RUN mkdir -p /home/bot/config

ENTRYPOINT ["python", "-m", "misarmy_talkbot"]
CMD []
