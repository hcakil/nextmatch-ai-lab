import json
from pathlib import Path

import pytest

from evals.agent_loader import AgentLoadError, load_cases, load_run, load_runs


def make_case(case_id: str = "cand-001", **overrides) -> dict:
    case = {
        "id": case_id,
        "acceptable_programs": ["PRG-001"],
        "forbidden_programs": ["PRG-003"],
        "max_tool_calls": 6,
    }
    return {**case, **overrides}


def make_run(candidate_id: str = "cand-001") -> dict:
    return {
        "candidate_id": candidate_id,
        "model": "gemini-test",
        "prompt_version": "abc12345",
        "result": {
            "recommendations": [
                {
                    "program_id": "PRG-001",
                    "rank": 1,
                    "rationale": "A fit.",
                    "source_ids": ["PRG-001", "SYN-1001"],
                }
            ],
            "rejected": [],
            "reason": None,
            "tool_calls": [{"name": "search_programs", "args": {"query": "heart"}}],
        },
    }


def write_cases(path: Path, cases: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(case) for case in cases) + "\n", encoding="utf-8")
    return path


def write_json(path: Path, data: dict) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


# --- cases ---------------------------------------------------------------


def test_valid_cases_load_in_file_order(tmp_path):
    path = write_cases(tmp_path / "cases.jsonl", [make_case("cand-002"), make_case("cand-001")])
    assert [case.id for case in load_cases(path)] == ["cand-002", "cand-001"]


def test_a_case_with_no_acceptable_program_means_no_recommendation_is_correct(tmp_path):
    path = write_cases(tmp_path / "cases.jsonl", [make_case(acceptable_programs=[])])
    assert load_cases(path)[0].acceptable_programs == []


def test_a_program_in_both_lists_names_the_case_and_the_program(tmp_path):
    path = write_cases(
        tmp_path / "cases.jsonl",
        [make_case("cand-007", acceptable_programs=["PRG-001"], forbidden_programs=["PRG-001"])],
    )
    with pytest.raises(AgentLoadError) as error:
        load_cases(path)
    assert "cand-007" in str(error.value)
    assert "PRG-001" in str(error.value)


def test_missing_field_names_file_line_and_field(tmp_path):
    bad = make_case("cand-002")
    del bad["forbidden_programs"]
    path = write_cases(tmp_path / "cases.jsonl", [make_case(), bad])
    with pytest.raises(AgentLoadError) as error:
        load_cases(path)
    message = str(error.value)
    assert "cases.jsonl:2" in message
    assert "forbidden_programs" in message


def test_wrong_type_names_the_field(tmp_path):
    path = write_cases(tmp_path / "cases.jsonl", [make_case(max_tool_calls="many")])
    with pytest.raises(AgentLoadError, match="max_tool_calls"):
        load_cases(path)


def test_duplicate_case_id_names_the_id(tmp_path):
    path = write_cases(tmp_path / "cases.jsonl", [make_case(), make_case()])
    with pytest.raises(AgentLoadError, match="cand-001"):
        load_cases(path)


def test_invalid_json_names_the_line(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text("{not json}\n", encoding="utf-8")
    with pytest.raises(AgentLoadError, match="cases.jsonl:1"):
        load_cases(path)


def test_the_note_is_optional(tmp_path):
    path = write_cases(tmp_path / "cases.jsonl", [make_case(), make_case("cand-002", note="Why.")])
    cases = load_cases(path)
    assert cases[0].note == ""
    assert cases[1].note == "Why."


# --- saved runs ----------------------------------------------------------


def test_valid_saved_run_loads(tmp_path):
    run = load_run(write_json(tmp_path / "cand-001.json", make_run()))
    assert run.candidate_id == "cand-001"
    assert run.model == "gemini-test"
    assert run.result.recommendations[0].program_id == "PRG-001"
    assert run.result.tool_calls[0].name == "search_programs"


def test_saved_run_with_missing_field_names_file_and_field(tmp_path):
    data = make_run()
    del data["model"]
    with pytest.raises(AgentLoadError) as error:
        load_run(write_json(tmp_path / "cand-001.json", data))
    assert "cand-001.json" in str(error.value)
    assert "model" in str(error.value)


def test_saved_run_with_a_missing_nested_field_names_the_path(tmp_path):
    data = make_run()
    del data["result"]["tool_calls"]
    with pytest.raises(AgentLoadError, match=r"result\.tool_calls"):
        load_run(write_json(tmp_path / "cand-001.json", data))


def test_unknown_fields_in_a_saved_run_are_ignored(tmp_path):
    data = make_run()
    data["new_top_level_field"] = 1
    data["result"]["new_result_field"] = {"anything": True}
    data["result"]["recommendations"][0]["confidence"] = 0.9
    assert load_run(write_json(tmp_path / "cand-001.json", data)).candidate_id == "cand-001"


def test_invalid_json_in_a_saved_run_names_the_file(tmp_path):
    path = tmp_path / "cand-001.json"
    path.write_text("{not json", encoding="utf-8")
    with pytest.raises(AgentLoadError, match="cand-001.json"):
        load_run(path)


def test_a_folder_loads_every_json_file_sorted_by_name(tmp_path):
    write_json(tmp_path / "cand-002.json", make_run("cand-002"))
    write_json(tmp_path / "cand-001.json", make_run("cand-001"))
    (tmp_path / "notes.txt").write_text("not a run", encoding="utf-8")
    assert [run.candidate_id for run in load_runs(tmp_path)] == ["cand-001", "cand-002"]


def test_two_files_for_the_same_candidate_are_rejected(tmp_path):
    write_json(tmp_path / "a.json", make_run("cand-001"))
    write_json(tmp_path / "b.json", make_run("cand-001"))
    with pytest.raises(AgentLoadError, match="cand-001"):
        load_runs(tmp_path)
