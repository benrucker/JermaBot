"""Configuration for the owner-only coding agent feature."""
import os
from dataclasses import dataclass
from pathlib import Path


AGENT_TIMEOUT_SECONDS = 900
AGENT_MAX_TURNS = 50

# The call that names a turn's edits (agent_title).
AGENT_TITLE_MODEL = 'claude-opus-5'
AGENT_TITLE_MAX_TURNS = 10
AGENT_TITLE_TIMEOUT_SECONDS = 180


@dataclass(frozen=True)
class AgentRepo:
    """A repository the coding agent may work in.

    Its key in AGENT_REPOS is the repo's directory name inside the
    workspace. See agent_workspace for how the harness manages that
    workspace.
    """
    slug: str  # "owner/name" on GitHub
    base_branch: str


AGENT_REPOS: dict[str, AgentRepo] = {
    'jermabot': AgentRepo('benrucker/JermaBot', 'develop'),
    'shigure-js': AgentRepo('ecfidler/shigure-js', 'main'),
    'whid10': AgentRepo('benrucker/whid10', 'main'),
    'whid': AgentRepo('benrucker/whid', 'main'),
}

AGENT_BRANCH_PREFIX = 'jermabot'
AGENT_COMMIT_NAME = 'JermaBot'
# Deliberately non-resolving (RFC 2606 reserved TLD). A bare
# <username>@users.noreply.github.com address links commits to whoever owns
# that GitHub username, and github.com/Jermabot is a real, unrelated account.
AGENT_COMMIT_EMAIL = 'jermabot@jermabot.invalid'
AGENT_REQUEST_SOURCE = 'Discord'
# The last line of every pull request the agent opens. It marks a pull
# request as the agent's when the identity record is gone and GitHub is
# all that is left to search (R3.3).
AGENT_PR_FOOTER = ("Opened by the JermaBot coding agent at the owner's "
                   f'request via {AGENT_REQUEST_SOURCE}.')


def _env_dir(var: str, default: str) -> Path:
    return Path(os.environ.get(var, default)).expanduser().resolve()


def get_workspace_root() -> Path:
    """Directory containing the pre-cloned target repos."""
    return _env_dir('JERMABOT_AGENT_REPOS_DIR', '~/jermabot-agent/repos')


def get_conversations_root() -> Path:
    """Directory holding per-conversation checkouts and their state file."""
    return _env_dir('JERMABOT_AGENT_CONVERSATIONS_DIR',
                    '~/jermabot-agent/conversations')


def get_github_token() -> str | None:
    """Fine-grained PAT for GitHub access (git auth and pull requests)."""
    return os.environ.get('GITHUB_TOKEN')
