import json

import pytest
from langchain_core.messages import AIMessage

from agent import cli, llm
from agent.models import ModelAnswer, RecommendationDraft
from tests.fakes import ScriptedChatModel, tool_call_message

CANDIDATE = {
    "target_specialty": "Internal Medicine",
    "research_summary": "Heart failure research.",
    "visa_need": "J-1",
}


@pytest.fixture
def candidate_file(tmp_path):
    path = tmp_path / "cand.json"
    path.write_text(json.dumps(CANDIDATE), encoding="utf-8")
    return path


@pytest.fixture
def data_dir(tmp_path):
    folder = tmp_path / "data"
    folder.mkdir()
    program = {
        "id": "PRG-A", "institution": "Fictional A Hospital", "specialty": "Internal Medicine",
        "visa_types": ["J-1"], "tier": 1, "city": "Northvale", "state": "NV",
        "research_areas": "heart failure and remote monitoring",
    }
    publication = {
        "id": "SYN-1", "title": "A trial", "authors": ["Lindqvist H"], "year": 2022,
        "abstract": "An abstract.", "program_id": "PRG-A",
    }
    (folder / "programs.jsonl").write_text(json.dumps(program) + "\n", encoding="utf-8")
    (folder / "program_publications.jsonl").write_text(
        json.dumps(publication) + "\n", encoding="utf-8"
    )
    return folder


def scripted_model() -> ScriptedChatModel:
    return ScriptedChatModel(
        replies=[
            tool_call_message("search_programs", {"query": "heart failure"}),
            AIMessage(content="Done."),
        ],
        final_answer=ModelAnswer(
            recommendations=[
                RecommendationDraft(
                    program_id="PRG-A",
                    rationale="Heart failure research matches.",
                    source_ids=["PRG-A", "SYN-1"],
                )
            ]
        ),
    )


def test_a_run_prints_rank_program_rationale_sources_and_tool_calls(
    candidate_file, data_dir, capsys
):
    code = cli.main([str(candidate_file), "--data-dir", str(data_dir)], model=scripted_model())
    output = capsys.readouterr().out
    assert code == cli.EXIT_OK
    assert "1. PRG-A" in output
    assert "Heart failure research matches." in output
    assert "Sources: PRG-A, SYN-1" in output
    assert 'search_programs({"query": "heart failure"})' in output


def test_json_flag_prints_the_full_result(candidate_file, data_dir, capsys):
    cli.main([str(candidate_file), "--data-dir", str(data_dir), "--json"], model=scripted_model())
    data = json.loads(capsys.readouterr().out)
    assert data["recommendations"][0]["program_id"] == "PRG-A"
    assert data["tool_calls"][0]["name"] == "search_programs"


def test_invalid_candidate_names_the_field_and_makes_no_model_call(tmp_path, data_dir, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"research_summary": "x", "visa_need": None}), encoding="utf-8")
    model = scripted_model()
    code = cli.main([str(bad), "--data-dir", str(data_dir)], model=model)
    assert code == cli.EXIT_USAGE
    assert "target_specialty" in capsys.readouterr().err
    assert model.position == 0


def test_missing_candidate_file_is_a_usage_error(tmp_path, data_dir, capsys):
    code = cli.main([str(tmp_path / "nope.json"), "--data-dir", str(data_dir)])
    assert code == cli.EXIT_USAGE
    assert "Cannot read the candidate file" in capsys.readouterr().err


def test_broken_catalog_is_a_usage_error(candidate_file, data_dir, capsys):
    (data_dir / "programs.jsonl").write_text("{not json}\n", encoding="utf-8")
    code = cli.main([str(candidate_file), "--data-dir", str(data_dir)])
    assert code == cli.EXIT_USAGE
    assert "line 1" in capsys.readouterr().err


def test_missing_key_is_a_usage_error_and_prints_no_key(
    candidate_file, data_dir, capsys, monkeypatch
):
    monkeypatch.setattr(llm, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    code = cli.main([str(candidate_file), "--data-dir", str(data_dir)])
    assert code == cli.EXIT_USAGE
    assert "GEMINI_API_KEY" in capsys.readouterr().err


def test_invalid_model_output_has_its_own_exit_code(candidate_file, data_dir, capsys):
    model = scripted_model()
    model.final_answer = ValueError("bad structure")
    code = cli.main([str(candidate_file), "--data-dir", str(data_dir)], model=model)
    assert code == cli.EXIT_INVALID_MODEL_OUTPUT
    assert "invalid" in capsys.readouterr().err
