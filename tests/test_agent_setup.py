from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from cogs import agent


@pytest.mark.parametrize('track', [None, 'beta'])
async def test_agent_cog_is_added_off_production(agent_dirs, track):
    bot = SimpleNamespace(track=track, add_cog=AsyncMock())

    await agent.setup(bot)

    [call] = bot.add_cog.await_args_list
    assert isinstance(call.args[0], agent.Agent)


async def test_agent_cog_is_not_added_on_production(agent_dirs):
    bot = SimpleNamespace(track='production', add_cog=AsyncMock())

    await agent.setup(bot)

    bot.add_cog.assert_not_awaited()
