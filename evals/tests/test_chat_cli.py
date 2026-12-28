"""End-to-end tests: real files in a temporary folder, the real command, exit codes and output."""

import json
from pathlib import Path

import pytest

from chat_helpers import chat_case, key, saved_turn, step, transcript, write_lines, write_transcripts
from evals.chat_cli import EXIT_CONVERSATION_WRONG, EXIT_OK, EXIT_USAGE_ERROR
from evals.chat_cli import main as chat_main
from evals.chat_loader import ChatLoadError, load_chat_cases, load_transcripts
from evals.cli import main

ROOT = Path(__file__).resolve().parents[2] / "data" / "synthetic"


@pytest.fixture
def files(tmp_path):
    cases = write_lines(tmp_path / "chat_cases.jsonl", [chat_case("chat-a"), chat_case("chat-b")])
    keys = write_lines(tmp_path / "agent_cases.jsonl", [key()])
    return cases, keys, tmp_path / "runs"


def run(files, items, *extra):
    cases, keys, runs = files
    write_transcripts(runs, items)
    return chat_main([str(cases), str(keys), str(runs), *extra])


def test_two_good_conversations_exit_zero_and_print_a_summary(files, capsys):
    code = run(files, [transcript("chat-a"), transcript("chat-b")])
    out = capsys.readouterr().out
    assert code == EXIT_OK
    assert "chat-a  asks_for_missing:pass" in out
    assert "model: gemini-2.5-flash  prompt: test0001" in out
    assert "expected_program: 2 of 2 passing" in out
    assert "2 of 2 cases fully passing; blocking failures: 0" in out


def test_recommending_too_early_exits_one(files, capsys):
    early = transcript("chat-a", turns=[saved_turn("recommendations", ["PRG-001"]), saved_turn("recommendations", ["PRG-001"])])
    code = run(files, [early, transcript("chat-b")])
    out = capsys.readouterr().out
    assert code == EXIT_CONVERSATION_WRONG
    assert "asks_for_missing:FAIL (turn 1 recommended PRG-001 instead of asking for the visa)" in out
    assert "blocking failures: 1" in out


def test_a_forbidden_program_exits_one(files):
    bad = transcript("chat-a", turns=[saved_turn("needs_info", missing=["visa"]), saved_turn("recommendations", ["PRG-003"])])
    assert run(files, [bad, transcript("chat-b")]) == EXIT_CONVERSATION_WRONG


def test_a_missing_transcript_exits_one_and_says_so(files, capsys):
    code = run(files, [transcript("chat-a")])
    out = capsys.readouterr().out
    assert code == EXIT_CONVERSATION_WRONG
    assert "chat-b  NO SAVED TRANSCRIPT" in out


def test_a_status_difference_alone_is_reported_without_failing(files, capsys):
    odd = transcript("chat-b", turns=[saved_turn("needs_info", missing=["visa"]), saved_turn("answer", ["PRG-001"])])
    code = run(files, [transcript("chat-a"), odd])
    out = capsys.readouterr().out
    assert code == EXIT_OK
    assert "turn_statuses:FAIL" in out


def test_a_transcript_with_the_wrong_number_of_turns_is_a_usage_error(files, capsys):
    short = transcript("chat-a", turns=[saved_turn("needs_info", missing=["visa"])])
    assert run(files, [short, transcript("chat-b")]) == EXIT_USAGE_ERROR
    assert "has 1 turns, the case has 2" in capsys.readouterr().err


def test_a_transcript_without_a_case_is_a_usage_error(files, capsys):
    assert run(files, [transcript("chat-a"), transcript("chat-b"), transcript("chat-z")]) == EXIT_USAGE_ERROR
    assert "transcript for case 'chat-z' has no case" in capsys.readouterr().err


def test_an_unknown_answer_key_is_a_usage_error(tmp_path, capsys):
    cases = write_lines(tmp_path / "c.jsonl", [chat_case("chat-a", answer_key="cand-999")])
    keys = write_lines(tmp_path / "k.jsonl", [key()])
    runs = write_transcripts(tmp_path / "runs", [transcript("chat-a")])
    assert chat_main([str(cases), str(keys), str(runs)]) == EXIT_USAGE_ERROR
    assert "case 'chat-a': unknown answer key 'cand-999'" in capsys.readouterr().err


def test_a_missing_folder_is_a_usage_error(files, capsys):
    cases, keys, runs = files
    assert chat_main([str(cases), str(keys), str(runs)]) == EXIT_USAGE_ERROR
    assert "not a folder of saved transcripts" in capsys.readouterr().err


def test_the_output_file_has_every_case_and_the_totals(files, tmp_path):
    out_file = tmp_path / "out" / "chat-results.json"
    run(files, [transcript("chat-a"), transcript("chat-b")], "--output", str(out_file))
    data = json.loads(out_file.read_text())
    assert data["total"] == 2 and data["blocking_failures"] == 0
    assert [item["id"] for item in data["cases"]] == ["chat-a", "chat-b"]


def test_the_chat_word_reaches_the_chat_command_from_the_main_entry(files, capsys):
    cases, keys, runs = files
    write_transcripts(runs, [transcript("chat-a"), transcript("chat-b")])
    assert main(["chat", str(cases), str(keys), str(runs)]) == EXIT_OK


# --- loading


def test_a_bad_cases_line_names_file_line_and_field(tmp_path):
    path = write_lines(tmp_path / "c.jsonl", [chat_case(turns=[step("needs_info")])])
    with pytest.raises(ChatLoadError, match=r"c\.jsonl:1: .*must name the missing field"):
        load_chat_cases(path)


def test_a_repeated_case_id_is_rejected(tmp_path):
    path = write_lines(tmp_path / "c.jsonl", [chat_case(), chat_case()])
    with pytest.raises(ChatLoadError, match="duplicate id 'chat-a'"):
        load_chat_cases(path)


def test_a_transcript_missing_a_field_names_the_field(tmp_path):
    broken = transcript()
    del broken["turns"][0]["reply"]
    folder = write_transcripts(tmp_path / "runs", [broken])
    with pytest.raises(ChatLoadError, match="turns.0.reply"):
        load_transcripts(folder)


def test_two_transcripts_for_one_case_are_rejected(tmp_path):
    folder = write_transcripts(tmp_path / "runs", [transcript()])
    (folder / "copy.json").write_text(json.dumps(transcript()))
    with pytest.raises(ChatLoadError, match="duplicate case id 'chat-a'"):
        load_transcripts(folder)


def test_the_committed_cases_load_with_the_evals_own_reader():
    cases = load_chat_cases(ROOT / "chat_cases.jsonl")
    assert len(cases) == 4
