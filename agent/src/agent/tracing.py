import os

from dotenv import load_dotenv
from langchain_core.callbacks import BaseCallbackHandler

from agent.llm import ENV_FILE

# The base URL is optional: Langfuse defaults to its EU cloud.
REQUIRED_VARIABLES = ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")


class MissingTracingCredentialsError(RuntimeError):
    """Raised when a Langfuse credential is not set; raised before any request is made."""


def check_credentials() -> None:
    """Fail early, naming the missing variables (never their values)."""
    load_dotenv(ENV_FILE)
    missing = [name for name in REQUIRED_VARIABLES if not os.environ.get(name)]
    if missing:
        raise MissingTracingCredentialsError(
            f"--trace needs {', '.join(missing)}. Set it in agent/.env (see agent/.env.example)."
        )


def create_handler() -> BaseCallbackHandler:
    """The Langfuse callback handler. Imported here so a run without --trace never loads it."""
    from langfuse.langchain import CallbackHandler

    return CallbackHandler()


def flush() -> None:
    """Send pending events: the command is short-lived and would otherwise lose the last ones."""
    from langfuse import get_client

    get_client().flush()


def trace_config(handler: BaseCallbackHandler, candidate_id: str, prompt_version: str) -> dict:
    """The run config that attaches the handler and tags the trace so it matches a saved run."""
    return {
        "callbacks": [handler],
        "metadata": {"langfuse_tags": [f"candidate:{candidate_id}", f"prompt:{prompt_version}"]},
    }
