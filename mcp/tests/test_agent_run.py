import json
import sys

import pytest
from agent.llm import MissingCredentialsError
from agent.models import ModelAnswer, RecommendationDraft
from agent.saving import prompt_version
from fakes import ScriptedChatModel, tool_call_message
from langchain_core.messages import AIMessage

from mcp_server import agent_run
from mcp_server.agent_run import EXIT_INVALID_MODEL_OUTPUT, EXIT_OK, EXIT_SERVER, EXIT_USAGE, main
from mcp_server.server import DEFAULT_DATA_DIR, load_catalog

CANDIDATE = {
    "target_specialty": "Internal Medicine",
    "research_summary": "Heart failure research.",
    "visa_need": "J-1",
}


def answer() -> ModelAnswer:
    return ModelAnswer(
        recommendations=[
            RecommendationDraft(
                program_id="PRG-001", rationale="Heart failure research matches.",
                source_ids=["PRG-001", "SYN-1001"],
            )
        ]
    )


def model_that_searches(query="heart failure") -> ScriptedChatModel:
    return ScriptedChatModel(
        replies=[tool_call_message("search_programs", {"query": query}), AIMessage(content="Done.")],
        final_answer=answer(),
    )


def model_that_must_not_be_called() -> ScriptedChatModel:
    return ScriptedChatModel(replies=[], final_answer=None)  # any call raises IndexError


@pytest.fixture
def candidate_file(tmp_path):
    path = tmp_path / "cand-001.json"
    path.write_text(json.dumps(CANDIDATE), encoding="utf-8")
    return path


def test_one_candidate_is_run_through_the_server_and_saved_like_a_local_run(candidate_file, tmp_path, capsys):
    save = tmp_path / "runs"
    code = main([str(candidate_file), "--save", str(save)], model=model_that_searches())
    assert code == EXIT_OK
    saved = json.loads((save / "cand-001.json").read_text())
    assert set(saved) == {"candidate_id", "model", "prompt_version", "code_version", "result"}
    assert saved["candidate_id"] == "cand-001"
    assert saved["result"]["recommendations"][0]["program_id"] == "PRG-001"
    assert [c["name"] for c in saved["result"]["tool_calls"]] == ["search_programs"]
    # the model saw the same instructions as in a local run
    assert saved["prompt_version"] == prompt_version(load_catalog(DEFAULT_DATA_DIR))
    err = capsys.readouterr().err
    assert "searches 1" in err and "rejected by the server 0" in err


def test_a_folder_runs_every_candidate(candidate_file, tmp_path):
    other = candidate_file.parent / "cand-002.json"
    other.write_text(json.dumps(CANDIDATE), encoding="utf-8")
    save = tmp_path / "runs"
    code = main([str(candidate_file.parent), "--save", str(save)], model=model_that_searches())
    assert code == EXIT_OK
    assert sorted(p.name for p in save.glob("*.json")) == ["cand-001.json", "cand-002.json"]


def test_a_search_the_server_rejects_is_counted_and_reported(candidate_file, tmp_path, capsys):
    code = main([str(candidate_file), "--save", str(tmp_path / "runs")],
                model=model_that_searches("what's the best program?"))
    assert code == EXIT_OK
    err = capsys.readouterr().err
    assert "rejected by the server 1" in err
    assert "rejected:" in err and "validation error" in err


def test_an_invalid_candidate_stops_before_any_model_call(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"target_specialty": "Internal Medicine"}))
    code = main([str(bad), "--save", str(tmp_path / "runs")], model=model_that_must_not_be_called())
    assert code == EXIT_USAGE
    assert "bad.json" in capsys.readouterr().err
    assert not (tmp_path / "runs").exists()


def test_a_folder_without_candidates_is_a_usage_error(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert main([str(empty), "--save", str(tmp_path / "runs")], model=model_that_must_not_be_called()) == EXIT_USAGE


def test_a_broken_catalog_stops_before_any_model_call(candidate_file, tmp_path, capsys):
    data = tmp_path / "data"
    data.mkdir()
    (data / "programs.jsonl").write_text("{not json}\n")
    code = main([str(candidate_file), "--save", str(tmp_path / "runs"), "--data-dir", str(data)],
                model=model_that_must_not_be_called())
    assert code == EXIT_USAGE
    assert "programs.jsonl" in capsys.readouterr().err


def test_missing_credentials_stop_the_command_after_the_run_folder_exists(candidate_file, tmp_path, monkeypatch, capsys):
    def no_key():
        raise MissingCredentialsError("GEMINI_API_KEY is not set.")

    monkeypatch.setattr(agent_run, "load_model", no_key)
    save = tmp_path / "runs"
    assert main([str(candidate_file), "--save", str(save)]) == EXIT_USAGE
    assert "GEMINI_API_KEY" in capsys.readouterr().err
    assert save.is_dir() and list(save.iterdir()) == []


def test_a_server_that_cannot_start_stops_before_any_model_call(candidate_file, tmp_path, monkeypatch, capsys):
    from mcp.client.stdio import StdioServerParameters

    monkeypatch.setattr(
        agent_run, "server_parameters",
        lambda data_dir: StdioServerParameters(command=sys.executable, args=["-c", "import sys; sys.exit(1)"]),
    )
    code = main([str(candidate_file), "--save", str(tmp_path / "runs")], model=model_that_must_not_be_called())
    assert code == EXIT_SERVER
    assert "cannot start the MCP server" in capsys.readouterr().err


def test_an_invalid_final_answer_saves_nothing_and_exits_1(candidate_file, tmp_path, capsys):
    model = ScriptedChatModel(replies=[AIMessage(content="Done.")], final_answer=ValueError("not an answer"))
    save = tmp_path / "runs"
    code = main([str(candidate_file), "--save", str(save)], model=model)
    assert code == EXIT_INVALID_MODEL_OUTPUT
    assert list(save.glob("*.json")) == []
    assert "cand-001" in capsys.readouterr().err
