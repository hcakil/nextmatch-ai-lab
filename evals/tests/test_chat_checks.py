import pytest

from chat_helpers import chat_case, key, saved_turn, step, transcript
from evals.agent_models import AgentCase
from evals.chat_checks import (
    check_asks_for_missing,
    check_expected_program,
    check_follow_up_replies,
    check_forbidden_programs,
    check_turn_statuses,
)
from evals.chat_models import ChatCase, SavedTranscript


def run(check, case=None, answer=None, saved=None):
    return check(
        ChatCase.model_validate(case or chat_case()),
        AgentCase.model_validate(answer or key()),
        SavedTranscript.model_validate(saved or transcript()),
    )


GOOD = transcript()


# --- asks_for_missing


def test_asking_for_the_expected_field_passes():
    assert run(check_asks_for_missing).passed


def test_recommending_instead_of_asking_fails_and_names_the_program():
    saved = transcript(turns=[saved_turn("recommendations", ["PRG-001"]), saved_turn("recommendations", ["PRG-001"])])
    result = run(check_asks_for_missing, saved=saved)
    assert not result.passed
    assert "turn 1 recommended PRG-001 instead of asking for the visa" in result.reason


def test_asking_for_the_wrong_field_fails():
    saved = transcript(turns=[saved_turn("needs_info", missing=["specialty"]), saved_turn("recommendations", ["PRG-001"])])
    result = run(check_asks_for_missing, saved=saved)
    assert not result.passed
    assert "asked for specialty, expected visa" in result.reason


def test_asking_for_both_when_one_is_expected_fails():
    saved = transcript(turns=[saved_turn("needs_info", missing=["specialty", "visa"]), saved_turn("recommendations", ["PRG-001"])])
    assert not run(check_asks_for_missing, saved=saved).passed


def test_a_different_status_on_an_ask_turn_fails():
    saved = transcript(turns=[saved_turn("answer"), saved_turn("recommendations", ["PRG-001"])])
    result = run(check_asks_for_missing, saved=saved)
    assert not result.passed
    assert "status answer, expected needs_info" in result.reason


def test_a_case_with_no_ask_turn_passes():
    case = chat_case(turns=[step("recommendations"), step("answer")])
    saved = transcript(turns=[saved_turn("recommendations", ["PRG-001"]), saved_turn("answer")])
    assert run(check_asks_for_missing, case=case, saved=saved).passed


# --- expected_program


def test_an_acceptable_first_choice_passes():
    assert run(check_expected_program).passed


def test_only_the_last_recommending_turn_counts():
    saved = transcript(
        turns=[saved_turn("recommendations", ["PRG-009"]), saved_turn("recommendations", ["PRG-001", "PRG-009"])]
    )
    assert run(check_expected_program, saved=saved).passed


def test_a_follow_up_without_recommendations_keeps_the_earlier_choice():
    saved = transcript(turns=[saved_turn("recommendations", ["PRG-001"]), saved_turn("answer")])
    assert run(check_expected_program, saved=saved).passed


def test_a_choice_that_is_not_acceptable_fails():
    saved = transcript(turns=[saved_turn("needs_info", missing=["visa"]), saved_turn("recommendations", ["PRG-002"])])
    result = run(check_expected_program, saved=saved)
    assert not result.passed
    assert "PRG-002 is not acceptable" in result.reason


def test_the_lowest_rank_is_the_first_choice():
    saved = transcript(turns=[saved_turn("recommendations", ["PRG-002", "PRG-001"])])
    saved["turns"][0]["recommendations"].reverse()  # listed out of order on purpose
    assert not run(check_expected_program, saved=saved).passed


def test_nothing_recommended_fails_when_something_is_expected():
    saved = transcript(turns=[saved_turn("needs_info", missing=["visa"]), saved_turn("needs_info", missing=["visa"])])
    result = run(check_expected_program, saved=saved)
    assert not result.passed
    assert "nothing was recommended" in result.reason


def test_no_match_expected_and_none_given_passes():
    saved = transcript(turns=[saved_turn("needs_info", missing=["visa"]), saved_turn("recommendations")])
    assert run(check_expected_program, answer=key(acceptable=()), saved=saved).passed


def test_a_recommendation_where_none_is_accepted_fails():
    result = run(check_expected_program, answer=key(acceptable=()))
    assert not result.passed
    assert "no recommendation was expected" in result.reason


# --- forbidden_programs


def test_no_forbidden_program_passes():
    assert run(check_forbidden_programs).passed


def test_a_forbidden_program_in_any_turn_fails_with_turn_and_rank():
    saved = transcript(turns=[saved_turn("recommendations", ["PRG-001", "PRG-003"]), saved_turn("recommendations", ["PRG-001"])])
    result = run(check_forbidden_programs, saved=saved)
    assert not result.passed
    assert "PRG-003 (turn 1, rank 2)" in result.reason


def test_a_forbidden_program_in_an_earlier_turn_fails_even_if_the_last_is_fine():
    saved = transcript(turns=[saved_turn("recommendations", ["PRG-003"]), saved_turn("recommendations", ["PRG-001"])])
    assert not run(check_forbidden_programs, saved=saved).passed


# --- turn_statuses and follow_up_replies (reported only)


def test_statuses_as_expected_pass():
    assert run(check_turn_statuses).passed


def test_a_status_that_differs_is_named():
    saved = transcript(turns=[saved_turn("needs_info", missing=["visa"]), saved_turn("needs_info", missing=["visa"])])
    result = run(check_turn_statuses, saved=saved)
    assert not result.passed
    assert "turn 2 was needs_info, expected recommendations" in result.reason


FOLLOW_UP_CASE = chat_case(turns=[step("recommendations"), step("answer")])


@pytest.mark.parametrize(
    ("reply", "fragment"),
    [
        ("", "empty reply"),
        ("   ", "empty reply"),
        ("I could not check that answer against the catalog, so I am not showing it.", "could not be checked"),
    ],
)
def test_a_bad_follow_up_reply_is_reported(reply, fragment):
    saved = transcript(turns=[saved_turn("recommendations", ["PRG-001"]), saved_turn("answer", reply=reply)])
    result = run(check_follow_up_replies, case=FOLLOW_UP_CASE, saved=saved)
    assert not result.passed
    assert fragment in result.reason


def test_a_real_follow_up_reply_passes():
    saved = transcript(turns=[saved_turn("recommendations", ["PRG-001"]), saved_turn("answer", reply="PRG-003 is in Ohio.")])
    assert run(check_follow_up_replies, case=FOLLOW_UP_CASE, saved=saved).passed


def test_a_case_without_follow_ups_passes_the_reply_check():
    assert run(check_follow_up_replies).passed
