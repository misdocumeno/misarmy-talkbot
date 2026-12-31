"""Guild and global JSONC config load/save (Pydantic-validated)."""

from pathlib import Path

import aiofiles
import aiofiles.os
import discord
import json5
from pydantic import BaseModel, Field

from misarmy_talkbot.infra.locale import translations
from misarmy_talkbot.infra.locale.context import LocaleContext
from misarmy_talkbot.infra.locale.resolve import resolve_supported_locale
from misarmy_talkbot.observability.logger import logger
from misarmy_talkbot.paths import CONFIG_DIR


class ReplacementsSection(BaseModel):
    regex: dict[str, str]
    emojis: dict[str, str]
    stickers: dict[str, str]
    mentions: dict[str, str]
    roles: dict[str, str]
    channels: dict[str, str]


class NumbersSection(BaseModel):
    enabled: bool = True


class VoicePreset(BaseModel):
    voice: str
    pitch: float
    speed: float


class GuildConfig(BaseModel):
    locale: str
    replacements: ReplacementsSection
    numbers: NumbersSection = Field(default_factory=NumbersSection)
    voice_presets: dict[str, VoicePreset] = Field(..., alias='voicePresets')
    locale_overrides: dict[str, str] = Field(..., alias='localeOverrides')


with Path(__file__).with_name('default_config.jsonc').open() as f:
    default_config = f.read()

(CONFIG_DIR / 'guilds').mkdir(parents=True, exist_ok=True)


def locale_context(guild: discord.Guild | None) -> LocaleContext:
    """Build gettext inputs for a guild (or global defaults when ``guild`` is None)."""
    if guild is None:
        return LocaleContext(locale=translations.global_locale, overrides={})
    guild_config = config.get(guild)
    if guild_config is None:
        return LocaleContext(locale=translations.global_locale, overrides={})
    return LocaleContext(
        locale=guild_config.locale,
        overrides=guild_config.locale_overrides,
    )


def _config_path(guild: discord.Guild | None) -> Path:
    if guild is None:
        return CONFIG_DIR / 'global.jsonc'
    return CONFIG_DIR / 'guilds' / f'{guild.id}.jsonc'


def validate_config(
    config: str, guild: discord.Guild | None = None
) -> GuildConfig:
    validated = GuildConfig.model_validate(json5.loads(config))
    # Prefer Discord's guild locale when configured; map to a shipped catalog.
    if guild is not None and validated.locale == 'guild_preferred':
        requested = guild.preferred_locale.value.replace('-', '_')
        resolved = resolve_supported_locale(requested)
        if resolved != requested:
            logger.info(
                'guild_locale_resolved guild=%s requested=%r resolved=%r',
                guild,
                requested,
                resolved,
            )
        validated.locale = resolved
    elif guild is not None and not translations.is_supported_locale(
        validated.locale
    ):
        validated.locale = resolve_supported_locale(validated.locale)
    return validated


async def write_config_json(
    json: str, guild: discord.Guild | None = None
) -> None:
    """Persists to disk the given config for the given guild (global if None)."""
    path = _config_path(guild)
    async with aiofiles.open(path, 'w') as f:
        await f.write(json)


async def get_config_json(guild: discord.Guild | None = None) -> str | None:
    """
    Returns the config of the specified guild (global if None) as a json string.
    None if there is no config on disk.
    """
    global global_config
    path = _config_path(guild)
    if await aiofiles.os.path.exists(path):
        async with aiofiles.open(path) as f:
            return await f.read()


async def update_config(
    json: str, guild: discord.Guild | None = None, *, persist: bool = True
) -> None:
    """Sets the json as the new config in the specified guild (global if None).

    With ``persist=False`` only the in-memory copy is updated; used at boot when
    the json was just read from disk and writing it back would change nothing.
    """
    global global_config, config
    guild_config = validate_config(json, guild)
    translations.validate_locale(guild_config.locale, guild)
    if guild is not None:
        config[guild] = guild_config
    else:
        global_config = guild_config
    if persist:
        await write_config_json(json, guild)


async def set_default_config(guild: discord.Guild | None = None) -> None:
    """
    Sets the config of the specified guild (global if None)
    to the default one, but without writing it to disk.
    """
    global global_config
    if guild is None:
        global_config = validate_config(default_config)
    else:
        config[guild] = validate_config(default_config, guild)


config: dict[discord.Guild, GuildConfig] = {}
global_config = validate_config(default_config)
