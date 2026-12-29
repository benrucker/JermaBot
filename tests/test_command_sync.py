from types import SimpleNamespace
from unittest.mock import AsyncMock, PropertyMock, patch

import discord
import pytest

from jermabot import JermaBot

ADMIN_GUILD = SimpleNamespace(id=1, name='admin guild')


@pytest.fixture
def bot():
    bot = JermaBot('.', command_prefix='$', intents=discord.Intents.none())
    bot.guild_infos = {0: None}  # anything, so on_ready builds none

    @bot.tree.command(name='everywhere')
    async def everywhere(interaction): ...

    @bot.tree.command(name='admin-only', guild=discord.Object(ADMIN_GUILD.id))
    async def admin_only(interaction): ...

    bot.tree.sync = AsyncMock(return_value=[])
    with patch.object(JermaBot, 'guilds', new_callable=PropertyMock,
                      return_value=[ADMIN_GUILD]):
        yield bot


async def test_ready_syncs_only_the_global_commands(bot):
    await bot.on_ready()

    bot.tree.sync.assert_awaited_once_with()


async def test_reconnect_does_not_sync_again(bot):
    await bot.on_ready()
    await bot.on_ready()

    bot.tree.sync.assert_awaited_once_with()


async def test_nothing_syncs_before_ready(bot):
    with patch.object(bot, 'load_extension', AsyncMock()):
        await bot.setup_hook()

    bot.tree.sync.assert_not_awaited()


async def test_failed_sync_does_not_break_startup(bot):
    bot.tree.sync = AsyncMock(side_effect=RuntimeError('no'))

    await bot.on_ready()

    bot.tree.sync.assert_awaited_once_with()
