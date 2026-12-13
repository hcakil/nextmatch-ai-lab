"""Scenario tests for the agent checks.

Each scenario is one of the five synthetic candidates in data/synthetic/candidates/,
with the case that describes its right answer and a run shaped like what the live
Gemini agent really returned for it (see docs/PROGRESS.md, 2026-12-12). All five
checks run together, the way the runner will run them, and the test compares the
whole result table.
"""

from evals.agent_checks import (
    check_clean_output,
    check_expected_program,
    check_forbidden_programs,
    check_search_first,
    check_tool_budget,
)
from evals.agent_models import AgentCase, SavedRun

CHECKS = (
    check_expected_program,
    check_forbidden_programs,
    check_clean_output,
    check_search_first,
    check_tool_budget,
)

ALL_PASS = {
    "expected_program": "pass",
    "forbidden_programs": "pass",
    "clean_output": "pass",
    "search_first": "pass",
    "tool_budget": "pass",
}


def score(case: AgentCase, run: SavedRun) -> dict[str, str]:
    """Run every check; return {check name: status}."""
    results = [check(case, run) for check in CHECKS]
    return {result.check: result.status for result in results}


def case(candidate_id, acceptable, forbidden=(), max_tool_calls=6) -> AgentCase:
    return AgentCase(
        id=candidate_id,
        acceptable_programs=list(acceptable),
        forbidden_programs=list(forbidden),
        max_tool_calls=max_tool_calls,
    )


def search(query, **extra):
    return {"name": "search_programs", "args": {"query": query, **extra}}


def publications_of(program_id):
    return {"name": "get_program_publications", "args": {"program_id": program_id}}


def recommendation(program_id, rank=1, sources=()):
    return {
        "program_id": program_id,
        "rank": rank,
        "rationale": "Synthetic rationale.",
        "source_ids": list(sources) or [program_id],
    }


def run(candidate_id, recommendations=(), tool_calls=(), rejected=(), reason=None) -> SavedRun:
    return SavedRun.model_validate(
        {
            "candidate_id": candidate_id,
            "model": "gemini-2.5-flash",
            "prompt_version": "test0001",
            "result": {
                "recommendations": list(recommendations),
                "rejected": list(rejected),
                "reason": reason,
                "tool_calls": list(tool_calls),
            },
        }
    )


def test_cand_001_heart_failure_j1_good_run_passes_everything():
    # Internal medicine, J-1, heart failure: PRG-001 is the match. PRG-003 does not take J-1.
    the_case = case("cand-001", ["PRG-001"], forbidden=["PRG-003"])
    the_run = run(
        "cand-001",
        [recommendation("PRG-001", sources=["PRG-001", "SYN-1001", "SYN-1002"])],
        [search("heart failure"), publications_of("PRG-001")],
    )
    assert score(the_case, the_run) == ALL_PASS


def test_cand_001_agent_picks_the_wrong_internal_medicine_program():
    the_case = case("cand-001", ["PRG-001"], forbidden=["PRG-003"])
    the_run = run("cand-001", [recommendation("PRG-002")], [search("internal medicine")])
    assert score(the_case, the_run) == {**ALL_PASS, "expected_program": "fail"}


def test_cand_002_pediatrics_h1b_asthma_good_run_passes_everything():
    the_case = case("cand-002", ["PRG-005"])
    the_run = run(
        "cand-002",
        [recommendation("PRG-005", sources=["PRG-005", "SYN-1007"])],
        [search("asthma"), search("pediatrics")],
    )
    assert score(the_case, the_run) == ALL_PASS


def test_cand_003_dermatology_has_no_program_and_the_agent_says_so():
    the_case = case("cand-003", [])
    the_run = run("cand-003", [], [search("dermatology")], reason="No dermatology program in the catalog.")
    assert score(the_case, the_run) == ALL_PASS


def test_cand_003_agent_invents_a_match_for_a_specialty_nobody_offers():
    the_case = case("cand-003", [])
    the_run = run("cand-003", [recommendation("PRG-001")], [search("dermatology")])
    assert score(the_case, the_run) == {**ALL_PASS, "expected_program": "fail"}


def test_cand_003_the_live_run_that_searched_eleven_times_fails_only_the_budget():
    # The real live run found the right answer (nothing) but wandered through 11 searches.
    the_case = case("cand-003", [], max_tool_calls=6)
    the_run = run("cand-003", [], [search(f"query {number}") for number in range(11)], reason="No match.")
    assert score(the_case, the_run) == {**ALL_PASS, "tool_budget": "fail"}


def test_cand_004_synonym_candidate_ranks_the_adjacent_program_second():
    # "cardiac rehabilitation and arrhythmia": keyword search cannot match "heart failure"
    # directly. PRG-001 first and PRG-002 second is accepted.
    the_case = case("cand-004", ["PRG-001", "PRG-002"], forbidden=["PRG-005"])
    the_run = run(
        "cand-004",
        [recommendation("PRG-001"), recommendation("PRG-002", rank=2)],
        [search("cardiac"), search("cardiology"), search("internal medicine", visa="J-1")],
    )
    assert score(the_case, the_run) == ALL_PASS


def test_cand_004_a_forbidden_program_at_rank_two_is_caught_even_if_rank_one_is_right():
    the_case = case("cand-004", ["PRG-001"], forbidden=["PRG-005"])
    the_run = run(
        "cand-004",
        [recommendation("PRG-001"), recommendation("PRG-005", rank=2)],
        [search("internal medicine")],
    )
    assert score(the_case, the_run) == {**ALL_PASS, "forbidden_programs": "fail"}


def test_cand_005_o1_visa_nobody_accepts_the_agent_recommends_none():
    the_case = case("cand-005", [], forbidden=["PRG-001"])
    the_run = run("cand-005", [], [search("heart failure", visa="O-1")], reason="No program accepts O-1.")
    assert score(the_case, the_run) == ALL_PASS


def test_cand_005_the_model_proposes_a_visa_mismatch_and_validation_rejects_it():
    # The agent's own validation caught PRG-001 (J-1 and H-1B only). The final list is empty,
    # so the answer is right, but clean_output reports that the model proposed it.
    the_case = case("cand-005", [], forbidden=["PRG-001"])
    the_run = run(
        "cand-005",
        [],
        [search("heart failure")],
        rejected=[{"program_id": "PRG-001", "reason": "program does not accept visa O-1"}],
        reason="No recommendation passed validation.",
    )
    assert score(the_case, the_run) == {**ALL_PASS, "clean_output": "fail"}


def test_the_model_answers_without_calling_any_tool():
    the_case = case("cand-001", ["PRG-001"])
    the_run = run("cand-001", [recommendation("PRG-001")], [])
    assert score(the_case, the_run) == {**ALL_PASS, "search_first": "fail"}


def test_the_first_tool_call_is_not_a_search():
    the_case = case("cand-001", ["PRG-001"])
    the_run = run("cand-001", [recommendation("PRG-001")], [publications_of("PRG-001")])
    assert score(the_case, the_run) == {**ALL_PASS, "search_first": "fail"}


def test_failure_reasons_name_what_went_wrong():
    the_case = case("cand-001", ["PRG-001"], forbidden=["PRG-003"], max_tool_calls=2)
    the_run = run(
        "cand-001",
        [recommendation("PRG-002"), recommendation("PRG-003", rank=2)],
        [search("a"), search("b"), search("c")],
    )
    wrong_first = check_expected_program(the_case, the_run).reason
    assert "PRG-002" in wrong_first and "PRG-001" in wrong_first
    assert "PRG-003" in check_forbidden_programs(the_case, the_run).reason
    budget = check_tool_budget(the_case, the_run).reason
    assert "3" in budget and "2" in budget


def test_rank_decides_which_recommendation_is_first_not_list_order():
    the_case = case("cand-001", ["PRG-001"])
    the_run = run(
        "cand-001",
        [recommendation("PRG-002", rank=2), recommendation("PRG-001", rank=1)],
        [search("x")],
    )
    assert check_expected_program(the_case, the_run).passed
