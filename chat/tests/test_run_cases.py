import json
import re

import pytest
from agent.llm import MissingCredentialsError
from agent.models import ModelAnswer, RecommendationDraft
from chat import run_cases, turn, versions
from chat.cases import ChatCase, load_cases
from chat.profile import ProfileUpdate
from chat.run_cases import Transcript, main, run_case

from .conftest import DATA_DIR
from .fakes import ScriptedChatModel

ANSWER = ModelAnswer(
    recommendations=[RecommendationDraft(program_id="PRG-001", rationale="Fits.", source_ids=["SYN-1001"])]
)
SPECIALTY = ProfileUpdate(target_specialty="Internal Medicine", research_summary="Heart failure.")
J1 = ProfileUpdate(mentioned_visa=True, visa_need="J-1")


def case_row(case_id, answer_key="cand-001"):
    return {
        "id": case_id,
        "answer_key": answer_key,
        "turns": [
            {"message": "Internal medicine, heart failure research.", "expect": "needs_info", "missing": "visa"},
            {"message": "J-1 please.", "expect": "recommendations"},
        ],
    }


@pytest.fixture
def cases_file(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text("\n".join(json.dumps(case_row(name)) for name in ("case-one", "case-two")) + "\n")
    return path


def run(cases_file, save, model):
    return main([str(cases_file), "--save", str(save), "--data-dir", str(DATA_DIR)], model=model)


def test_run_case_records_every_turn(catalog):
    case = ChatCase.model_validate(case_row("case-one"))
    model = ScriptedChatModel(updates=[SPECIALTY, J1], final_answer=ANSWER)
    first, second = run_case(case, model, catalog)
    assert (first.status, first.missing) == ("needs_info", ["visa"])
    assert first.user == "Internal medicine, heart failure research."
    assert first.recommendations == []
    assert (second.status, second.missing) == ("recommendations", [])
    assert [r.program_id for r in second.recommendations] == ["PRG-001"]
    assert "PRG-001" in second.reply


def test_run_case_starts_every_case_with_an_empty_session(catalog):
    case = ChatCase.model_validate(case_row("case-one"))
    model = ScriptedChatModel(updates=[SPECIALTY, J1, SPECIALTY, J1], final_answer=ANSWER)
    run_case(case, model, catalog)
    again = run_case(case, model, catalog)
    assert again[0].status == "needs_info"  # nothing carried over from the first run


def test_main_saves_one_transcript_per_case(cases_file, tmp_path):
    save = tmp_path / "runs"
    model = ScriptedChatModel(updates=[SPECIALTY, J1, SPECIALTY, J1], final_answer=ANSWER)
    assert run(cases_file, save, model) == 0
    assert sorted(p.name for p in save.iterdir()) == ["case-one.json", "case-two.json"]
    transcript = Transcript.model_validate_json((save / "case-one.json").read_text())
    assert transcript.case_id == "case-one"
    assert transcript.model == "ScriptedChatModel"
    assert re.fullmatch(r"[0-9a-f]{8}", transcript.prompt_version)
    assert re.fullmatch(r"[0-9a-f]{8}", transcript.code_version)
    assert [t.status for t in transcript.turns] == ["needs_info", "recommendations"]


def test_a_transcript_has_no_credential_and_no_local_path(cases_file, tmp_path):
    save = tmp_path / "runs"
    run(cases_file, save, ScriptedChatModel(updates=[SPECIALTY, J1, SPECIALTY, J1], final_answer=ANSWER))
    text = "".join(p.read_text() for p in save.iterdir())
    for forbidden in ("/Users/", "GEMINI", "AIza", "pk-lf", "sk-lf", "@"):
        assert forbidden not in text


def test_a_case_that_fails_half_way_is_not_saved_and_the_others_are(cases_file, tmp_path, capsys):
    save = tmp_path / "runs"
    model = ScriptedChatModel(updates=[SPECIALTY, ValueError("bad json"), SPECIALTY, J1], final_answer=ANSWER)
    assert run(cases_file, save, model) == 1
    assert [p.name for p in save.iterdir()] == ["case-two.json"]
    assert "case-one: failed, not saved" in capsys.readouterr().err


def test_an_unreachable_model_fails_the_case_in_the_same_way(cases_file, tmp_path):
    save = tmp_path / "runs"
    model = ScriptedChatModel(updates=[ConnectionError("down"), SPECIALTY, J1], final_answer=ANSWER)
    assert run(cases_file, save, model) == 1
    assert [p.name for p in save.iterdir()] == ["case-two.json"]


def test_no_key_stops_before_any_model_call(cases_file, tmp_path, monkeypatch, capsys):
    def no_key():
        raise MissingCredentialsError("GEMINI_API_KEY is not set.")

    monkeypatch.setattr(run_cases, "load_model", no_key)
    save = tmp_path / "runs"
    assert main([str(cases_file), "--save", str(save), "--data-dir", str(DATA_DIR)]) == 2
    assert list(save.iterdir()) == []
    assert capsys.readouterr().err.startswith("error:")


def test_a_bad_cases_file_stops_with_a_usage_error(tmp_path, capsys):
    bad = tmp_path / "cases.jsonl"
    bad.write_text(json.dumps(case_row("case-one", answer_key="cand-999")) + "\n")
    assert run(bad, tmp_path / "runs", ScriptedChatModel()) == 2
    assert "unknown answer key 'cand-999'" in capsys.readouterr().err
    assert not (tmp_path / "runs").exists()  # nothing was created for a file that could not be used


def test_a_missing_data_folder_stops_with_a_usage_error(cases_file, tmp_path):
    code = main([str(cases_file), "--save", str(tmp_path / "runs"), "--data-dir", str(tmp_path / "nope")])
    assert code == 2


def test_the_committed_cases_can_be_played_with_a_scripted_model(catalog, tmp_path):
    # The plumbing works on the real file. What a live model does with these cases is task 4.3.
    cases = load_cases(DATA_DIR / "chat_cases.jsonl", DATA_DIR / "agent_cases.jsonl")
    for case in cases:
        updates = [ProfileUpdate(target_specialty="Internal Medicine", mentioned_visa=True, visa_need="J-1")]
        updates += [ProfileUpdate()] * (len(case.turns) - 1)
        turns = run_case(case, ScriptedChatModel(updates=updates, final_answer=ANSWER), catalog)
        assert len(turns) == len(case.turns)


# --- versions


def test_the_versions_are_short_and_stable(catalog):
    assert re.fullmatch(r"[0-9a-f]{8}", versions.prompt_version(catalog))
    assert versions.prompt_version(catalog) == versions.prompt_version(catalog)
    assert versions.code_version() == versions.code_version()


def test_editing_a_chat_instruction_changes_the_prompt_version(catalog, monkeypatch):
    before = versions.prompt_version(catalog)
    monkeypatch.setattr(turn, "READ_PROMPT", turn.READ_PROMPT + " Extra rule.")
    assert versions.prompt_version(catalog) != before


# --- against a running service ---


def remote_post(catalog, model):
    """A Post that calls the real app in process, as an HTTP client would."""
    from chat.app import create_app
    from fastapi.testclient import TestClient

    client = TestClient(create_app(catalog, model_factory=lambda: model, credentials_configured=lambda: True))

    def post(session_id, message):
        reply = client.post("/chat", json={"session_id": session_id, "message": message})
        if reply.status_code != 200:
            raise run_cases.RemoteError(f"HTTP {reply.status_code}")
        return reply.json()

    return post


def test_remote_run_records_the_same_turns_as_the_local_run(catalog):
    case = ChatCase.model_validate(case_row("case-one"))
    local = run_case(case, ScriptedChatModel(updates=[SPECIALTY, J1], final_answer=ANSWER), catalog)
    remote = run_cases.run_case_remote(case, remote_post(catalog, ScriptedChatModel(updates=[SPECIALTY, J1], final_answer=ANSWER)))
    assert [t.model_dump() for t in remote] == [t.model_dump() for t in local]


def test_remote_run_uses_a_new_session_for_every_case(catalog):
    case = ChatCase.model_validate(case_row("case-one"))
    post = remote_post(catalog, ScriptedChatModel(updates=[SPECIALTY, J1, SPECIALTY, J1], final_answer=ANSWER))
    first = run_cases.run_case_remote(case, post)
    second = run_cases.run_case_remote(case, post)
    assert second[0].status == "needs_info"  # not continued from the first run
    assert first[0].status == "needs_info"


def test_remote_run_stops_on_an_error_answer(catalog):
    case = ChatCase.model_validate(case_row("case-one"))

    def post(session_id, message):
        raise run_cases.RemoteError("HTTP 429 demo_limit_reached")

    with pytest.raises(run_cases.RemoteError):
        run_cases.run_case_remote(case, post)


def test_remote_run_rejects_an_answer_without_the_expected_fields():
    case = ChatCase.model_validate(case_row("case-one"))
    with pytest.raises(run_cases.RemoteError):
        run_cases.run_case_remote(case, lambda session_id, message: {"reply": "hi"})


def test_remote_main_saves_transcripts_without_a_model_or_key(cases_file, tmp_path, catalog, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    post = remote_post(catalog, ScriptedChatModel(updates=[SPECIALTY, J1, SPECIALTY, J1], final_answer=ANSWER))
    monkeypatch.setattr(run_cases, "http_post", lambda url: post)
    code = main([str(cases_file), "--save", str(tmp_path / "out"), "--data-dir", str(DATA_DIR), "--url", "https://demo.example"])
    assert code == 0
    saved = Transcript.model_validate_json((tmp_path / "out" / "case-one.json").read_text())
    assert saved.model == "remote: https://demo.example"
    assert [t.status for t in saved.turns] == ["needs_info", "recommendations"]


def test_remote_main_counts_a_failed_case_and_continues(cases_file, tmp_path, monkeypatch):
    def post(session_id, message):
        raise run_cases.RemoteError("HTTP 503 model_unavailable")

    monkeypatch.setattr(run_cases, "http_post", lambda url: post)
    code = main([str(cases_file), "--save", str(tmp_path / "out"), "--data-dir", str(DATA_DIR), "--url", "https://demo.example"])
    assert code == 1
    assert list((tmp_path / "out").glob("*.json")) == []
