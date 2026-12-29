from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from discord.ext import commands
from discord.ext.commands.view import StringView

from cogs.sound_player import SoundPlayer
from guild_info import GuildInfo


@pytest.fixture
def ginfo():
    info = GuildInfo.__new__(GuildInfo)
    info.volume = 0.5
    return info


@pytest.fixture
def cog(ginfo):
    return SoundPlayer(SimpleNamespace(get_guildinfo=lambda guild_id: ginfo))


@pytest.fixture
def source():
    audio = MagicMock(spec=discord.AudioSource)
    audio.is_opus.return_value = False
    return discord.PCMVolumeTransformer(audio, volume=0.5)


def make_ctx(source, interaction=True):
    voice_client = MagicMock(spec=discord.VoiceClient)
    voice_client.source = source
    return SimpleNamespace(
        guild=SimpleNamespace(id=1),
        voice_client=voice_client,
        interaction=object() if interaction else None,
        send=AsyncMock(),
        message=SimpleNamespace(add_reaction=AsyncMock()),
    )


async def test_volume_without_argument_reports_current_volume(cog, ginfo, source):
    ginfo.volume = 0.29  # 0.29 * 100 == 28.999999999999996
    ctx = make_ctx(source)

    await cog.volume.callback(cog, ctx)

    ctx.send.assert_awaited_once_with('Volume is currently at 29, bro.')
    assert ginfo.volume == 0.29
    assert source.volume == 0.5


@pytest.mark.parametrize('volume, reply', [
    (0, '🔇 50% → 0%'),
    (25, '🔈 50% → 25%'),
    (100, '🔊 50% → 100%'),
])
async def test_volume_sets_saved_and_playing_volume(cog, ginfo, source, volume, reply):
    ctx = make_ctx(source)

    await cog.volume.callback(cog, ctx, volume)

    assert ginfo.volume == volume / 100
    assert source.volume == volume / 100
    ctx.send.assert_awaited_once_with(reply)


async def test_prefix_volume_zero_reacts_with_mute(cog, ginfo, source):
    ctx = make_ctx(source, interaction=False)

    await cog.volume.callback(cog, ctx, 0)

    assert ginfo.volume == 0
    assert [c.args[0] for c in ctx.message.add_reaction.await_args_list] == ['🔇', '⬇']
    ctx.send.assert_not_awaited()


async def test_volume_argument_is_optional_when_registered():
    bot = commands.Bot('$', intents=discord.Intents.none())
    await bot.add_cog(SoundPlayer(bot))

    payload = bot.tree.get_command('volume').to_dict(bot.tree)

    [option] = payload['options']
    assert option['name'] == 'volume'
    assert option['type'] == discord.AppCommandOptionType.integer.value
    assert option['required'] is False


@pytest.mark.parametrize('text, expected', [('', None), ('0', 0), ('25', 25)])
async def test_prefix_volume_parses_argument(text, expected):
    bot = commands.Bot('$', intents=discord.Intents.none())
    await bot.add_cog(SoundPlayer(bot))
    command = bot.get_command('volume')
    ctx = commands.Context(
        message=MagicMock(attachments=[]), bot=bot, view=StringView(text), command=command,
    )

    await command._parse_arguments(ctx)

    assert (ctx.args[2:] or [None]) == [expected]
