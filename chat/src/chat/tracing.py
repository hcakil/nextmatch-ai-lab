"""Optional Langfuse tracing of each turn, switched on by CHAT_TRACE=1.

It reuses the agent's tracing helpers. With tracing off nothing here runs, the Langfuse library
is never imported and no tracing credential is read.
"""

import os
from collections.abc import Mapping

from agent import tracing
from agent.tracing import MissingTracingCredentialsError

__all__ = ["MissingTracingCredentialsError", "Tracer", "build_tracer", "check_credentials"]

check_credentials = tracing.check_credentials


class Tracer:
    def config(self, session_id: str) -> dict:
        """The run config for one turn: the Langfuse handler, and the session id as the Langfuse session."""
        return {
            "callbacks": [tracing.create_handler()],
            "metadata": {"langfuse_session_id": session_id, "langfuse_tags": ["chat"]},
        }

    def flush(self) -> None:
        tracing.flush()


def build_tracer(env: Mapping[str, str] | None = None) -> Tracer | None:
    """None unless CHAT_TRACE=1. When on, fails early if a Langfuse credential is missing."""
    env = os.environ if env is None else env
    if env.get("CHAT_TRACE") != "1":
        return None
    try:
        check_credentials()
    except MissingTracingCredentialsError:
        names = [name for name in tracing.REQUIRED_VARIABLES if not os.environ.get(name)]
        raise MissingTracingCredentialsError(
            f"CHAT_TRACE=1 needs {', '.join(names)}. Set them in the environment or in agent/.env."
        ) from None
    return Tracer()
