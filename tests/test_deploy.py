"""The beta bot deploying itself when an agent pull request merges.

GitHub and git are mocked at the boundary: pull_request_state answers for
`gh`, and _pull_and_apply stands in for the pull and the reload/restart.
"""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from cogs.deploy import Deploy
from cogs.utils.agent_workspace import WorkspaceError

PR_URL = 'https://github.com/benrucker/JermaBot/pull/1'
OTHER_URL = 'https://github.com/benrucker/whid10/pull/2'

OPEN = {'state': 'OPEN', 'mergedAt': None}
MERGED = {'state': 'MERGED', 'mergedAt': '2026-12-10T00:00:00Z'}
CLOSED = {'state': 'CLOSED', 'mergedAt': None}


def make_conversation(**pr_urls):
    return SimpleNamespace(pr_urls=dict(pr_urls), lock=asyncio.Lock())


class FakeBot:
    def __init__(self, track: str, conversations: dict):
        self.track = track
        workspace = SimpleNamespace(pull_request_state=AsyncMock())
        self.agent = SimpleNamespace(service=SimpleNamespace(
            conversations=conversations, workspace=workspace))

    def get_cog(self, name: str):
        return self.agent if name == 'Agent' else None


def make_cog(track: str = 'beta', **conversations) -> Deploy:
    cog = Deploy(FakeBot(track, conversations))
    cog._pull_and_apply = AsyncMock()
    return cog


def pr_state(cog: Deploy) -> AsyncMock:
    return cog.bot.agent.service.workspace.pull_request_state


async def test_an_open_pull_request_is_not_a_merge():
    cog = make_cog(a=make_conversation(jermabot=PR_URL))
    pr_state(cog).return_value = OPEN

    assert not await cog._check_agent_merges()


async def test_a_merged_pull_request_is_reported_once():
    cog = make_cog(a=make_conversation(jermabot=PR_URL))
    pr_state(cog).return_value = MERGED

    assert await cog._check_agent_merges()
    assert not await cog._check_agent_merges()
    pr_state(cog).assert_awaited_once_with(PR_URL)


async def test_a_closed_pull_request_is_not_a_merge_and_is_not_asked_about_again():
    cog = make_cog(a=make_conversation(jermabot=PR_URL))
    pr_state(cog).return_value = CLOSED

    assert not await cog._check_agent_merges()
    assert not await cog._check_agent_merges()
    pr_state(cog).assert_awaited_once_with(PR_URL)


async def test_other_repos_pull_requests_are_ignored():
    cog = make_cog(a=make_conversation(whid10=OTHER_URL))
    pr_state(cog).return_value = MERGED

    assert not await cog._check_agent_merges()
    pr_state(cog).assert_not_awaited()


async def test_a_merge_is_seen_after_the_conversation_forgot_the_pull_request():
    conversation = make_conversation(jermabot=PR_URL)
    cog = make_cog(a=conversation)
    pr_state(cog).return_value = OPEN
    await cog._check_agent_merges()

    conversation.pr_urls.clear()
    pr_state(cog).return_value = MERGED

    assert await cog._check_agent_merges()


async def test_a_failed_check_is_tried_again():
    cog = make_cog(a=make_conversation(jermabot=PR_URL))
    pr_state(cog).side_effect = WorkspaceError('gh fell over')
    assert not await cog._check_agent_merges()

    pr_state(cog).side_effect = None
    pr_state(cog).return_value = MERGED

    assert await cog._check_agent_merges()


async def test_the_deploy_waits_for_a_running_turn(monkeypatch):
    conversation = make_conversation(jermabot=PR_URL)
    cog = make_cog(a=conversation)
    monkeypatch.setattr(Deploy, '_AGENT_IDLE_POLL_SECONDS', 0)

    await conversation.lock.acquire()
    deploy = asyncio.create_task(cog._deploy_agent_merge())
    for _ in range(5):
        await asyncio.sleep(0)
    cog._pull_and_apply.assert_not_awaited()

    conversation.lock.release()
    await deploy
    cog._pull_and_apply.assert_awaited_once()


@pytest.mark.parametrize('track, watching', [('beta', True),
                                             ('production', False)])
async def test_only_the_beta_track_watches_for_merges(monkeypatch, track,
                                                      watching):
    monkeypatch.setattr(Deploy, '_run_webhook_server', AsyncMock())
    monkeypatch.setattr(Deploy, '_watch_agent_merges', AsyncMock())
    cog = make_cog(track)

    await cog.cog_load()

    assert (cog._merge_watch_task is not None) == watching
    await cog.cog_unload()
