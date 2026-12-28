"""Play the scripted conversations against the service and save one transcript per case.

    uv run python -m chat.run_cases ../data/synthetic/chat_cases.jsonl --save <folder>

The model is the live one (Gemini, key from the environment). Scoring is a separate step that
needs no model: `python -m evals chat` reads the saved transcripts.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable
from pathlib import Path

from agent.catalog import Catalog
from agent.graph import InvalidModelOutputError
from agent.llm import MissingCredentialsError, load_model
from agent.loader import CatalogLoadError
from agent.models import Recommendation
from agent.saving import model_name
from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import BaseModel

from chat.app import MODEL_UNAVAILABLE
from chat.cases import CaseFileError, ChatCase, load_cases
from chat.data import DEFAULT_DATA_DIR, load_catalog
from chat.session import Session
from chat.turn import run_turn
from chat.versions import code_version, prompt_version

EXIT_OK = 0
EXIT_CASE_FAILED = 1
EXIT_USAGE = 2


class TurnRecord(BaseModel):
    user: str
    status: str
    missing: list[str]
    recommendations: list[Recommendation]
    tool_calls: list[str]
    reply: str


class Transcript(BaseModel):
    case_id: str
    model: str
    prompt_version: str
    code_version: str
    turns: list[TurnRecord]


def run_case(case: ChatCase, model: BaseChatModel, catalog: Catalog) -> list[TurnRecord]:
    """Play one case in a fresh session. An error in any turn propagates: a half run is not saved."""
    session = Session()
    records = []
    for step in case.turns:
        reply = run_turn(session, step.message, model, catalog)
        records.append(
            TurnRecord(
                user=step.message,
                status=reply.status,
                missing=list(reply.missing),
                recommendations=reply.recommendations,
                tool_calls=reply.tool_calls,
                reply=reply.reply,
            )
        )
    return records


class RemoteError(Exception):
    """The running service did not give a usable answer."""


Post = Callable[[str, str], dict]  # (session_id, message) -> the JSON body of a 200 answer


def http_post(base_url: str, timeout: float = 150.0) -> Post:
    """A `Post` for a running service. The timeout covers a service that is waking from sleep."""

    def post(session_id: str, message: str) -> dict:
        body = json.dumps({"session_id": session_id, "message": message}).encode()
        request = urllib.request.Request(
            base_url.rstrip("/") + "/chat", data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as error:
            try:
                code = json.loads(error.read())["error"]["code"]
            except (ValueError, KeyError, TypeError):
                code = "unknown"
            raise RemoteError(f"HTTP {error.code} {code}") from None
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            raise RemoteError(f"{type(error).__name__}") from None

    return post


def run_case_remote(case: ChatCase, post: Post) -> list[TurnRecord]:
    """Play one case against a running service, in a new session. An error in any turn propagates."""
    session_id = f"cases-{uuid.uuid4().hex}"
    records = []
    for step in case.turns:
        body = post(session_id, step.message)
        try:
            records.append(
                TurnRecord(
                    user=step.message,
                    status=body["status"],
                    missing=body["missing"],
                    recommendations=body["recommendations"],
                    tool_calls=body["tool_calls"],
                    reply=body["reply"],
                )
            )
        except (KeyError, TypeError, ValueError):
            raise RemoteError("the answer does not have the expected fields") from None
    return records


def save_transcript(
    folder: Path, case: ChatCase, model: BaseChatModel | str, catalog: Catalog, turns: list[TurnRecord]
) -> Path:
    transcript = Transcript(
        case_id=case.id,
        model=model if isinstance(model, str) else model_name(model),
        prompt_version=prompt_version(catalog),
        code_version=code_version(),
        turns=turns,
    )
    path = folder / f"{case.id}.json"
    path.write_text(json.dumps(transcript.model_dump(mode="json"), indent=2) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None, model: BaseChatModel | None = None) -> int:
    """`model` lets tests pass a scripted model."""
    parser = argparse.ArgumentParser(prog="chat.run_cases", description="Play the scripted conversations and save transcripts.")
    parser.add_argument("cases", type=Path, help="the chat_cases.jsonl file")
    parser.add_argument("--save", type=Path, required=True, help="folder for the transcripts")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="folder with the catalog and agent_cases.jsonl")
    parser.add_argument("--url", help="play the cases against a running service (for example the public demo) instead of in process")
    args = parser.parse_args(argv)

    # Everything that can be wrong without a model is checked before the model is paid for.
    try:
        cases = load_cases(args.cases, args.data_dir / "agent_cases.jsonl")
        catalog = load_catalog(args.data_dir)
    except (CaseFileError, CatalogLoadError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE
    try:
        args.save.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        print(f"error: cannot create the save folder: {error}", file=sys.stderr)
        return EXIT_USAGE
    if args.url:
        return _run_remote(args.url, cases, catalog, args.save)
    try:
        chat_model = model or load_model()
    except MissingCredentialsError as error:
        print(f"error: {error}", file=sys.stderr)
        return EXIT_USAGE

    failed = 0
    for case in cases:
        try:
            turns = run_case(case, chat_model, catalog)
        except (InvalidModelOutputError, *MODEL_UNAVAILABLE) as error:
            print(f"{case.id}: failed, not saved ({type(error).__name__}: {error})", file=sys.stderr)
            failed += 1
            continue
        save_transcript(args.save, case, chat_model, catalog, turns)
        print(f"{case.id}: {' -> '.join(turn.status for turn in turns)}", file=sys.stderr)
    return EXIT_CASE_FAILED if failed else EXIT_OK


def _run_remote(url: str, cases: list[ChatCase], catalog: Catalog, save: Path, post: Post | None = None) -> int:
    """The model name is "remote: <url>". The versions are those of this checkout, which equal the
    deployed ones only when the service runs the same commit."""
    post = post or http_post(url)
    failed = 0
    for case in cases:
        try:
            turns = run_case_remote(case, post)
        except RemoteError as error:
            print(f"{case.id}: failed, not saved ({error})", file=sys.stderr)
            failed += 1
            continue
        save_transcript(save, case, f"remote: {url}", catalog, turns)
        print(f"{case.id}: {' -> '.join(turn.status for turn in turns)}", file=sys.stderr)
    return EXIT_CASE_FAILED if failed else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())

