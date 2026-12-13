"""End-to-end tests: real files in a temporary folder, the real command, exit codes and output."""

import json
from pathlib import Path

import pytest

from agent_helpers import FIVE_CASES, five_good_runs, run_dict, write_cases, write_runs
from evals.agent_cli import EXIT_ANSWER_WRONG, EXIT_OK, EXIT_USAGE_ERROR
from evals.agent_cli import main as agent_main
from evals.cli import main

DATASET = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "records.jsonl"


@pytest.fixture
def cases_file(tmp_path: Path) -> Path:
    return write_cases(tmp_path / "cases.jsonl", FIVE_CASES)


def test_five_correct_runs_exit_zero_and_print_a_summary(tmp_path, cases_file, capsys):
    runs = write_runs(tmp_path / "runs", five_good_runs())

    code = agent_main([str(cases_file), str(runs)])

    out = capsys.readouterr().out
    assert code == EXIT_OK
    assert "cand-001  expected_program:pass" in out
    assert "model: gemini-2.5-flash  prompt: test0001" in out
    assert "expected_program: 5 of 5 passing" in out
    assert "5 of 5 cases fully passing; blocking failures: 0" in out


def test_a_wrong_first_choice_exits_one_and_names_the_program(tmp_path, cases_file, capsys):
    items = five_good_runs()
    items[0] = run_dict("cand-001", ["PRG-002"])
    runs = write_runs(tmp_path / "runs", items)

    code = agent_main([str(cases_file), str(runs)])

    assert code == EXIT_ANSWER_WRONG
    assert "first recommendation PRG-002 is not acceptable" in capsys.readouterr().out


def test_a_forbidden_program_exits_one(tmp_path, cases_file):
    items = five_good_runs()
    items[3] = run_dict("cand-004", ["PRG-001", "PRG-005"])
    runs = write_runs(tmp_path / "runs", items)

    assert agent_main([str(cases_file), str(runs)]) == EXIT_ANSWER_WRONG


def test_behavior_failures_are_reported_but_exit_zero(tmp_path, cases_file, capsys):
    items = five_good_runs()
    items[2] = run_dict("cand-003", [], [f"query {n}" for n in range(11)])  # too many searches
    items[1] = run_dict("cand-002", ["PRG-005"], rejected=[("PRG-009", "unknown program")])
    runs = write_runs(tmp_path / "runs", items)

    code = agent_main([str(cases_file), str(runs)])

    out = capsys.readouterr().out
    assert code == EXIT_OK
    assert "tool_budget:FAIL (11 tool calls, limit is 6)" in out
    assert "clean_output:FAIL" in out
    assert "3 of 5 cases fully passing; blocking failures: 0" in out


def test_a_case_without_a_saved_run_exits_one(tmp_path, cases_file, capsys):
    runs = write_runs(tmp_path / "runs", five_good_runs()[:4])

    code = agent_main([str(cases_file), str(runs)])

    assert code == EXIT_ANSWER_WRONG
    assert "cand-005  NO SAVED RUN" in capsys.readouterr().out


def test_the_json_file_has_every_case_and_every_check(tmp_path, cases_file):
    runs = write_runs(tmp_path / "runs", five_good_runs())
    output = tmp_path / "out" / "results.json"

    agent_main([str(cases_file), str(runs), "--output", str(output)])

    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["models"] == ["gemini-2.5-flash"]
    assert data["prompt_versions"] == ["test0001"]
    assert [item["id"] for item in data["cases"]] == [case["id"] for case in FIVE_CASES]
    assert all(len(item["results"]) == 5 for item in data["cases"])
    assert data["check_totals"]["expected_program"] == 5
    assert data["blocking_failures"] == 0


def test_a_missing_cases_file_exits_two(tmp_path, capsys):
    runs = write_runs(tmp_path / "runs", five_good_runs())

    code = agent_main([str(tmp_path / "nope.jsonl"), str(runs)])

    assert code == EXIT_USAGE_ERROR
    assert "nope.jsonl" in capsys.readouterr().err


def test_a_missing_runs_folder_exits_two(tmp_path, cases_file, capsys):
    code = agent_main([str(cases_file), str(tmp_path / "no-runs")])

    assert code == EXIT_USAGE_ERROR
    assert "no-runs" in capsys.readouterr().err


def test_a_saved_run_with_a_missing_field_exits_two_naming_file_and_field(tmp_path, cases_file, capsys):
    items = five_good_runs()
    runs = write_runs(tmp_path / "runs", items)
    broken = json.loads((runs / "cand-002.json").read_text(encoding="utf-8"))
    del broken["model"]
    (runs / "cand-002.json").write_text(json.dumps(broken), encoding="utf-8")

    code = agent_main([str(cases_file), str(runs)])

    err = capsys.readouterr().err
    assert code == EXIT_USAGE_ERROR
    assert "cand-002.json" in err and "model" in err


def test_a_saved_run_with_no_case_exits_two_naming_the_candidate(tmp_path, cases_file, capsys):
    runs = write_runs(tmp_path / "runs", five_good_runs() + [run_dict("cand-099", ["PRG-001"])])

    code = agent_main([str(cases_file), str(runs)])

    assert code == EXIT_USAGE_ERROR
    assert "cand-099" in capsys.readouterr().err


def test_the_agent_word_after_evals_reaches_the_agent_runner(tmp_path, cases_file):
    runs = write_runs(tmp_path / "runs", five_good_runs())
    assert main(["agent", str(cases_file), str(runs)]) == EXIT_OK


def test_the_old_draft_command_still_works(capsys):
    assert main([str(DATASET)]) == EXIT_OK
    assert "5 of 5 records fully passing" in capsys.readouterr().out
