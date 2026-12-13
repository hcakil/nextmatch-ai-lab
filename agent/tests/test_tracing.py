import json
import re

import pytest
from langchain_core.callbacks import BaseCallbackHandler

from agent import cli, graph, tracing
from agent.catalog import Catalog
from agent.loader import load_programs, load_publications
from agent.models import CandidateProfile
from tests.test_cli import candidate_file, data_dir, scripted_model  # noqa: F401  (fixtures)


class RecordingHandler(BaseCallbackHandler):
    """Stands in for the Langfuse handler: notes the model calls and tool calls it is told about."""

    def __init__(self):
        self.tools: list[str] = []
        self.model_calls = 0

    def on_chat_model_start(self, serialized, messages, **kwargs):
        self.model_calls += 1

    def on_tool_start(self, serialized, input_str, **kwargs):
        self.tools.append(serialized["name"])


@pytest.fixture
def credentials(monkeypatch):
    monkeypatch.setattr(tracing, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-test-not-real")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-test-not-real")


@pytest.fixture
def stand_in(monkeypatch, credentials):
    """Replace the real Langfuse handler and flush; return the recorder and a list of flush calls."""
    handler = RecordingHandler()
    flushes: list[int] = []
    monkeypatch.setattr(tracing, "create_handler", lambda: handler)
    monkeypatch.setattr(tracing, "flush", lambda: flushes.append(1))
    return handler, flushes


def run_json(candidate_file, data_dir, capsys, *extra):  # noqa: F811
    cli.main([str(candidate_file), "--data-dir", str(data_dir), "--json", *extra], model=scripted_model())
    return json.loads(capsys.readouterr().out)


def test_the_graph_reports_model_and_tool_calls_to_the_callbacks(data_dir):  # noqa: F811
    programs = load_programs(data_dir / "programs.jsonl")
    catalog = Catalog(programs, load_publications(data_dir / "program_publications.jsonl", programs))
    candidate = CandidateProfile(
        target_specialty="Internal Medicine", research_summary="Heart failure.", visa_need="J-1"
    )
    handler = RecordingHandler()

    result = graph.run_agent(candidate, catalog, scripted_model(), {"callbacks": [handler]})

    assert handler.tools == ["search_programs"]
    assert handler.model_calls >= 1
    assert result == graph.run_agent(candidate, catalog, scripted_model())  # same result without callbacks


def test_trace_sends_the_run_to_the_handler_tags_it_and_flushes(
    candidate_file, data_dir, stand_in, monkeypatch  # noqa: F811
):
    handler, flushes = stand_in
    seen = {}
    real_run_agent = cli.run_agent
    monkeypatch.setattr(
        cli, "run_agent", lambda *args: seen.update(config=args[3]) or real_run_agent(*args)
    )

    code = cli.main(
        [str(candidate_file), "--data-dir", str(data_dir), "--trace"], model=scripted_model()
    )

    assert code == cli.EXIT_OK
    assert handler.tools == ["search_programs"]
    assert flushes == [1]
    tags = seen["config"]["metadata"]["langfuse_tags"]
    assert tags[0] == "candidate:cand"  # the fixture file is cand.json
    assert re.fullmatch(r"prompt:[0-9a-f]{8}", tags[1])


def test_tracing_does_not_change_the_result(candidate_file, data_dir, stand_in, capsys):  # noqa: F811
    plain = run_json(candidate_file, data_dir, capsys)
    traced = run_json(candidate_file, data_dir, capsys, "--trace")
    assert traced == plain


def test_without_the_flag_nothing_is_created_or_sent(
    candidate_file, data_dir, credentials, monkeypatch  # noqa: F811
):
    def fail(*args, **kwargs):
        raise AssertionError("tracing must not be used without --trace")

    monkeypatch.setattr(tracing, "create_handler", fail)
    monkeypatch.setattr(tracing, "flush", fail)

    code = cli.main([str(candidate_file), "--data-dir", str(data_dir)], model=scripted_model())

    assert code == cli.EXIT_OK


def test_missing_credential_names_the_variable_and_prints_no_value(
    candidate_file, data_dir, monkeypatch, capsys  # noqa: F811
):
    monkeypatch.setattr(tracing, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-secret-value-123")
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    monkeypatch.setattr(tracing, "create_handler", lambda: pytest.fail("no handler without credentials"))
    model = scripted_model()

    code = cli.main([str(candidate_file), "--data-dir", str(data_dir), "--trace"], model=model)

    err = capsys.readouterr().err
    assert code == cli.EXIT_USAGE
    assert "LANGFUSE_SECRET_KEY" in err
    assert "pk-secret-value-123" not in err
    assert model.position == 0  # no model call was made


def test_pending_traces_are_flushed_even_when_the_model_output_is_invalid(
    candidate_file, data_dir, stand_in  # noqa: F811
):
    _, flushes = stand_in
    model = scripted_model()
    model.final_answer = ValueError("bad structure")

    code = cli.main([str(candidate_file), "--data-dir", str(data_dir), "--trace"], model=model)

    assert code == cli.EXIT_INVALID_MODEL_OUTPUT
    assert flushes == [1]
