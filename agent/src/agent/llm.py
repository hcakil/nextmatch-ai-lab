import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_google_genai import ChatGoogleGenerativeAI

# agent/.env, two folders above this file (agent/src/agent/llm.py)
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class MissingCredentialsError(RuntimeError):
    """Raised when the model API key is not set; raised before any request is made."""


def load_model() -> BaseChatModel:
    """Create the Gemini chat model from the environment (never from a file in the repo)."""
    load_dotenv(ENV_FILE)
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise MissingCredentialsError(
            "GEMINI_API_KEY is not set. Copy agent/.env.example to agent/.env and fill it in."
        )
    model_name = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
    return ChatGoogleGenerativeAI(model=model_name, google_api_key=api_key)
