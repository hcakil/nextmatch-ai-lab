import json

import pytest
from chat.cases import CaseFileError, load_cases

from .conftest import DATA_DIR

AGENT_CASES = DATA_DIR / "agent_cases.jsonl"


def write(tmp_path, *cases):
    path = tmp_path / "cases.jsonl"
    path.write_text("\n".join(json.dumps(case) if isinstance(case, dict) else case for case in cases) + "\n")
    return path


def case(**changes):
    base = {
        "id": "case-a",
        "answer_key": "cand-001",
        "turns": [
            {"message": "Hello", "expect": "needs_info", "missing": "visa"},
            {"message": "J-1", "expect": "recommendations"},
        ],
    }
    return {**base, **changes}


def test_a_valid_case_is_loaded(tmp_path):
    (loaded,) = load_cases(write(tmp_path, case()), AGENT_CASES)
    assert loaded.id == "case-a"
    assert loaded.answer_key == "cand-001"
    assert [turn.expect for turn in loaded.turns] == ["needs_info", "recommendations"]
    assert loaded.turns[0].missing == "visa"
    assert loaded.turns[1].missing is None


def test_an_unknown_answer_key_names_the_case_and_the_key(tmp_path):
    with pytest.raises(CaseFileError, match=r"case 'case-a': unknown answer key 'cand-999'"):
        load_cases(write(tmp_path, case(answer_key="cand-999")), AGENT_CASES)


def test_a_needs_info_turn_must_name_the_field(tmp_path):
    bad = case(turns=[{"message": "Hello", "expect": "needs_info"}])
    with pytest.raises(CaseFileError, match="line 1.*must name the missing field"):
        load_cases(write(tmp_path, bad), AGENT_CASES)


def test_only_a_needs_info_turn_names_a_field(tmp_path):
    bad = case(turns=[{"message": "Hello", "expect": "answer", "missing": "visa"}])
    with pytest.raises(CaseFileError, match="only a needs_info turn"):
        load_cases(write(tmp_path, bad), AGENT_CASES)


@pytest.mark.parametrize(
    "bad",
    [
        case(turns=[]),
        case(turns=[{"message": "", "expect": "answer"}]),
        case(turns=[{"message": "hi", "expect": "maybe"}]),
        case(turns=[{"message": "hi", "expect": "needs_info", "missing": "state"}]),
        case(id=""),
    ],
)
def test_a_malformed_case_is_rejected_with_its_line(tmp_path, bad):
    with pytest.raises(CaseFileError, match="cases.jsonl line 1"):
        load_cases(write(tmp_path, bad), AGENT_CASES)


def test_a_line_that_is_not_json_is_rejected_with_its_line(tmp_path):
    with pytest.raises(CaseFileError, match="line 2"):
        load_cases(write(tmp_path, case(), "{not json"), AGENT_CASES)


def test_a_repeated_id_is_rejected(tmp_path):
    with pytest.raises(CaseFileError, match="'case-a' appears twice"):
        load_cases(write(tmp_path, case(), case()), AGENT_CASES)


def test_an_empty_file_and_a_missing_file_are_rejected(tmp_path):
    with pytest.raises(CaseFileError, match="no cases"):
        load_cases(write(tmp_path), AGENT_CASES)
    with pytest.raises(CaseFileError, match="cannot read the cases file"):
        load_cases(tmp_path / "nope.jsonl", AGENT_CASES)


# --- the committed cases


def committed():
    return load_cases(DATA_DIR / "chat_cases.jsonl", AGENT_CASES)


def test_the_committed_cases_load_and_there_are_four():
    cases = committed()
    assert len(cases) == 4
    assert len({c.id for c in cases}) == 4


def test_the_committed_cases_cover_what_the_spec_asks_for():
    by_id = {c.id: c for c in committed()}
    assert by_id["chat-001-visa-omitted"].turns[0].missing == "visa"
    assert by_id["chat-002-specialty-omitted"].turns[0].missing == "specialty"
    first_message_complete = by_id["chat-003-follow-up-by-state"]
    assert [t.expect for t in first_message_complete.turns] == ["recommendations", "answer"]
    # the answer key of the visa case forbids a program that sponsors no visa
    visa_case = by_id["chat-004-visa-decides"]
    forbidden = {
        row["id"]: row["forbidden_programs"] for row in map(json.loads, AGENT_CASES.read_text().splitlines())
    }
    assert forbidden[visa_case.answer_key] == ["PRG-007"]


def test_every_committed_conversation_ends_with_a_turn_that_is_not_a_question():
    for item in committed():
        assert item.turns[-1].expect != "needs_info"
