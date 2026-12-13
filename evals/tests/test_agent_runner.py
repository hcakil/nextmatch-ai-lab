import pytest

from agent_helpers import FIVE_CASES, case_dict, five_good_runs, run_dict
from evals.agent_models import AgentCase, SavedRun
from evals.agent_runner import AgentRunError, run_agent_eval


def cases() -> list[AgentCase]:
    return [AgentCase.model_validate(item) for item in FIVE_CASES]


def runs(items: list[dict]) -> list[SavedRun]:
    return [SavedRun.model_validate(item) for item in items]


def test_five_correct_runs_pass_every_check():
    report = run_agent_eval(cases(), runs(five_good_runs()))

    assert report.total == 5
    assert report.fully_passing == 5
    assert report.blocking_failures == 0
    assert report.check_totals == {
        "expected_program": 5,
        "forbidden_programs": 5,
        "clean_output": 5,
        "search_first": 5,
        "tool_budget": 5,
    }


def test_cases_are_reported_in_case_file_order_not_run_order():
    reversed_runs = list(reversed(five_good_runs()))
    report = run_agent_eval(cases(), runs(reversed_runs))
    assert [item.id for item in report.cases] == ["cand-001", "cand-002", "cand-003", "cand-004", "cand-005"]


def test_a_wrong_answer_is_a_blocking_failure():
    items = five_good_runs()
    items[0] = run_dict("cand-001", ["PRG-002"], ["internal medicine"])  # wrong first choice

    report = run_agent_eval(cases(), runs(items))

    assert report.blocking_failures == 1
    assert report.fully_passing == 4
    assert report.cases[0].blocking_failed


def test_a_behavior_failure_alone_is_not_blocking():
    items = five_good_runs()
    items[2] = run_dict("cand-003", [], [f"query {n}" for n in range(11)])  # right answer, 11 searches

    report = run_agent_eval(cases(), runs(items))

    assert report.fully_passing == 4
    assert report.blocking_failures == 0
    assert report.check_totals["tool_budget"] == 4


def test_a_case_without_a_saved_run_is_reported_and_blocking():
    report = run_agent_eval(cases(), runs(five_good_runs()[:4]))  # cand-005 has no run

    missing = report.cases[4]
    assert missing.id == "cand-005"
    assert missing.missing_run
    assert missing.blocking_failed
    assert report.scored == 4
    assert report.blocking_failures == 1
    assert report.check_totals["expected_program"] == 4


def test_a_saved_run_without_a_case_is_an_error_naming_the_candidate():
    items = five_good_runs() + [run_dict("cand-099", ["PRG-001"])]
    with pytest.raises(AgentRunError, match="cand-099"):
        run_agent_eval(cases(), runs(items))


def test_model_and_prompt_version_are_collected_from_the_runs():
    items = five_good_runs()
    items[0] = run_dict("cand-001", ["PRG-001"], model="other-model", prompt_version="v2")

    report = run_agent_eval(cases(), runs(items))

    assert report.models == ["gemini-2.5-flash", "other-model"]
    assert report.prompt_versions == ["test0001", "v2"]


def test_one_check_failing_is_not_hidden_by_the_others():
    # Wrong and forbidden at once: both blocking checks must show their own failure.
    the_cases = [AgentCase.model_validate(case_dict("cand-001", ["PRG-001"], forbidden=["PRG-003"]))]
    the_runs = runs([run_dict("cand-001", ["PRG-003"])])

    report = run_agent_eval(the_cases, the_runs)

    failed = {result.check for result in report.cases[0].results if not result.passed}
    assert failed == {"expected_program", "forbidden_programs"}
