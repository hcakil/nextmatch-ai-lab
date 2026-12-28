import pytest
from agent.models import ModelAnswer, RecommendationDraft
from chat.app import create_app
from chat.profile import ProfileUpdate
from fastapi.testclient import TestClient
from review.models import ReviewDraft, SentenceVerdict
from review.reviewer import InvalidReviewError

from .fakes import ScriptedChatModel

ID = "session-0001"
RATIONALE = "Its research areas include heart failure outcomes. It accepts J-1 visas, which fits you."
ANSWER = ModelAnswer(recommendations=[RecommendationDraft(program_id="PRG-001", rationale=RATIONALE, source_ids=["PRG-001"])])
UPDATE = ProfileUpdate(target_specialty="Internal Medicine", mentioned_visa=True, visa_need="J-1")
REASON = "SECRET-REASON-TEXT"


def verdicts(first="supported", second="partly"):
    return ReviewDraft(
        verdicts=[
            SentenceVerdict(number=1, verdict=first, quote="heart failure outcomes", reason=REASON),
            SentenceVerdict(number=2, verdict=second, quote="Accepted visa types: J-1, H-1B", reason=REASON),
        ]
    )


def ask(catalog, drafts, review):
    model = ScriptedChatModel(updates=[UPDATE], final_answer=ANSWER, drafts=drafts)
    app = create_app(catalog, model_factory=lambda: model, credentials_configured=lambda: True, review=review)
    reply = TestClient(app, raise_server_exceptions=False).post("/chat", json={"session_id": ID, "message": "IM, J-1"})
    return reply, model


def test_without_the_flag_nothing_changes_and_the_reviewer_is_not_called(catalog):
    reply, model = ask(catalog, [verdicts()], review=False)
    body = reply.json()
    assert reply.status_code == 200 and body["status"] == "recommendations"
    assert "review" not in body and "Review of the reasons" not in body["reply"]
    assert model.draft_position == 0


def test_with_the_flag_an_unsupported_sentence_becomes_a_note_and_recommendations_are_unchanged(catalog):
    flagged, _ = ask(catalog, [verdicts()], review=True)
    plain, _ = ask(catalog, [], review=False)
    body = flagged.json()
    assert body["recommendations"] == plain.json()["recommendations"]
    assert 'PRG-001: "It accepts J-1 visas, which fits you." is only partly supported by the catalog.' in body["reply"]
    assert body["reply"].startswith(plain.json()["reply"])
    assert [(n["program_id"], n["verdict"], n["reason"]) for n in body["review"]] == [("PRG-001", "partly", REASON)]
    assert REASON not in body["reply"]  # the reviewer's free text stays out of the reply


def test_with_the_flag_and_everything_supported_there_is_no_note(catalog):
    reply, _ = ask(catalog, [verdicts("supported", "supported")], review=True)
    body = reply.json()
    assert body["review"] == [] and "Review of the reasons" not in body["reply"]


@pytest.mark.parametrize("failure", [ConnectionError("down"), InvalidReviewError("bad"), TimeoutError()])
def test_a_failed_review_does_not_fail_the_turn(catalog, failure, caplog):
    reply, _ = ask(catalog, [failure], review=True)
    body = reply.json()
    assert reply.status_code == 200 and body["status"] == "recommendations"
    assert "review" not in body and "Review of the reasons" not in body["reply"]
    assert type(failure).__name__ in caplog.text and "bad" not in caplog.text and "down" not in caplog.text


def test_the_flag_is_read_from_the_environment(monkeypatch):
    import chat.__main__ as entry

    seen = {}
    monkeypatch.setattr(entry, "create_app", lambda catalog, **kw: seen.update(kw) or object())
    monkeypatch.setattr(entry.uvicorn, "run", lambda *a, **k: None)
    monkeypatch.delenv("CHAT_TRACE", raising=False)
    monkeypatch.setenv("CHAT_REVIEW", "1")
    assert entry.main([]) == 0 and seen["review"] is True
    monkeypatch.delenv("CHAT_REVIEW")
    assert entry.main([]) == 0 and seen["review"] is False
