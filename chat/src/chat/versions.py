"""Versions that go into a saved transcript, so a run says which instructions and code produced it."""

import hashlib
import json
from pathlib import Path

from agent.catalog import Catalog
from agent.saving import VERSION_LENGTH
from agent.saving import code_version as agent_code_version
from agent.saving import prompt_version as agent_prompt_version

from chat import followup, turn

# The modules that decide how a conversation behaves. They sit next to this file.
CODE_MODULES = ("profile.py", "turn.py", "followup.py", "reply.py", "session.py")


def _digest(parts: list[str]) -> str:
    return hashlib.sha256("\n\x00\n".join(parts).encode("utf-8")).hexdigest()[:VERSION_LENGTH]


def prompt_version(catalog: Catalog) -> str:
    """The agent's prompt version plus the chat's own instruction texts and its state tool."""
    state_tool = followup.build_chat_tools(catalog)[-1]
    return _digest(
        [
            agent_prompt_version(catalog),
            turn.READ_PROMPT,
            followup.FOLLOW_UP_PROMPT,
            followup.LIMIT_NOTE,
            state_tool.name,
            state_tool.description,
            json.dumps(state_tool.args, sort_keys=True),
        ]
    )


def code_version() -> str:
    """The agent's code version plus a hash of the chat modules (syntax trees, so comments do not count)."""
    folder = Path(__file__).parent
    return _digest([agent_code_version(), agent_code_version([folder / name for name in CODE_MODULES])])
