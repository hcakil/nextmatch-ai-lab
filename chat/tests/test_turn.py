import pytest
from agent.graph import InvalidModelOutputError
from agent.models import ModelAnswer, RecommendationDraft
from chat import turn
from chat.profile import NOT_STATED, QUESTIONS, SPECIALTY, VISA, ProfileUpdate, VisaStatus
from chat.session import ANSWER, NEEDS_INFO, RECOMMENDATIONS, Session, TurnReply
from chat.turn import run_turn

from .fakes import ScriptedChatModel


def draft(program_id, source_ids, rationale="Fits the research."):
    return RecommendationDraft(program_id=program_id, rationale=rationale, source_ids=source_ids)


def im_j1_answer():
    return ModelAnswer(recommendations=[draft("PRG-001", ["SYN-1001", "SYN-1002"])])


def model(updates, final_answer=None):
    return ScriptedChatModel(updates=updates, final_answer=final_answer or im_j1_answer())


CARDIAC_FIRST = ProfileUpdate(target_specialty="internal medicine", research_summary="Heart failure outcomes.")
J1 = ProfileUpdate(mentioned_visa=True, visa_need="J-1")


def test_visa_missing_asks_and_gives_no_recommendation(catalog):
    chat_model = model([CARDIAC_FIRST])
    reply = run_turn(Session(), "Internal medicine, heart failure research.", chat_model, catalog)
    assert reply.status == NEEDS_INFO
    assert reply.missing == (VISA,)
    assert reply.reply == QUESTIONS[(VISA,)]
    assert reply.recommendations == []
    assert chat_model.agent_runs == 0


def test_both_missing_asks_for_both_in_one_message(catalog):
    chat_model = model([ProfileUpdate()])
    reply = run_turn(Session(), "Hello, I need help.", chat_model, catalog)
    assert reply.status == NEEDS_INFO
    assert reply.missing == (SPECIALTY, VISA)
    assert reply.reply == QUESTIONS[(SPECIALTY, VISA)]
    assert chat_model.agent_runs == 0


def test_answering_the_question_leads_to_a_recommendation(catalog):
    chat_model = model([CARDIAC_FIRST, J1])
    session = Session()
    run_turn(session, "Internal medicine, heart failure research.", chat_model, catalog)
    reply = run_turn(session, "I need a J-1.", chat_model, catalog)
    assert reply.status == RECOMMENDATIONS
    assert chat_model.agent_runs == 1


def test_the_reply_is_built_from_the_validated_result(catalog):
    chat_model = model([ProfileUpdate(target_specialty="Internal Medicine", mentioned_visa=True, visa_need="J-1")])
    reply = run_turn(Session(), "Internal medicine, J-1.", chat_model, catalog)
    assert [item.program_id for item in reply.recommendations] == ["PRG-001"]
    assert reply.recommendations[0].rank == 1
    for text in ("PRG-001", "Fits the research.", "SYN-1001", "SYN-1002"):
        assert text in reply.reply


def test_a_rejected_recommendation_is_not_shown(catalog):
    answer = ModelAnswer(
        recommendations=[
            draft("PRG-999", ["SYN-1001"]),  # not in the catalog
            draft("PRG-003", ["SYN-1004"]),  # sponsors no visa, the candidate needs a J-1
            draft("PRG-001", ["SYN-1001"]),
        ]
    )
    chat_model = model([ProfileUpdate(target_specialty="Internal Medicine", mentioned_visa=True, visa_need="J-1")], answer)
    reply = run_turn(Session(), "Internal medicine, J-1.", chat_model, catalog)
    assert [item.program_id for item in reply.recommendations] == ["PRG-001"]
    assert reply.rejected == 2
    assert "PRG-999" not in reply.reply
    assert "PRG-003" not in reply.reply


def test_nothing_fits_says_so_with_the_reason(catalog):
    answer = ModelAnswer(recommendations=[], no_match_reason="The catalog has no dermatology program.")
    update = ProfileUpdate(target_specialty="Dermatology", mentioned_visa=True, visa_need=None)
    session = Session()
    reply = run_turn(session, "Dermatology, no visa.", model([update], answer), catalog)
    assert reply.recommendations == []
    assert "No program fits" in reply.reply
    assert "no dermatology program" in reply.reply
    assert session.profile.specialty == "Dermatology"  # kept as the user wrote it


def test_the_specialty_uses_the_catalog_spelling(catalog):
    session = Session()
    run_turn(session, "internal medicine", model([ProfileUpdate(target_specialty="internal medicine")]), catalog)
    assert session.profile.specialty == "Internal Medicine"


def test_a_missing_summary_reaches_the_agent_as_the_fixed_text(catalog):
    update = ProfileUpdate(target_specialty="Internal Medicine", mentioned_visa=True, visa_need="J-1")
    chat_model = model([update])
    run_turn(Session(), "Internal medicine, J-1.", chat_model, catalog)
    first_human = next(m for m in chat_model.seen[0] if m.type == "human")
    assert NOT_STATED in first_human.content


def test_no_repeat_without_a_change(catalog, monkeypatch):
    sentinel = TurnReply(status=ANSWER, reply="follow-up")
    monkeypatch.setattr(turn, "follow_up", lambda *args: sentinel)
    chat_model = model([CARDIAC_FIRST, J1, ProfileUpdate()])
    session = Session()
    run_turn(session, "one", chat_model, catalog)
    run_turn(session, "two", chat_model, catalog)
    reply = run_turn(session, "Why the first one?", chat_model, catalog)
    assert reply is sentinel
    assert chat_model.agent_runs == 1


def test_a_new_research_summary_alone_does_not_rerun(catalog, monkeypatch):
    monkeypatch.setattr(turn, "follow_up", lambda *args: TurnReply(status=ANSWER, reply="ok"))
    chat_model = model([CARDIAC_FIRST, J1, ProfileUpdate(research_summary="Also, cardiac imaging.")])
    session = Session()
    for text in ("one", "two", "three"):
        run_turn(session, text, chat_model, catalog)
    assert chat_model.agent_runs == 1
    assert session.profile.research_summary == "Also, cardiac imaging."


@pytest.mark.parametrize(
    "change",
    [
        ProfileUpdate(mentioned_visa=True, visa_need="H-1B"),
        ProfileUpdate(mentioned_visa=True, visa_need=None),
        ProfileUpdate(target_specialty="Pediatrics"),
        ProfileUpdate(preferred_state="OH"),
    ],
)
def test_a_stated_change_runs_the_agent_again(catalog, change):
    chat_model = model([CARDIAC_FIRST, J1, change])
    session = Session()
    for text in ("one", "two", "three"):
        reply = run_turn(session, text, chat_model, catalog)
    assert reply.status == RECOMMENDATIONS
    assert chat_model.agent_runs == 2


def test_the_visa_change_is_in_the_new_profile(catalog):
    chat_model = model([CARDIAC_FIRST, J1, ProfileUpdate(mentioned_visa=True, visa_need=None)])
    session = Session()
    for text in ("one", "two", "three"):
        run_turn(session, text, chat_model, catalog)
    assert session.profile.visa_status is VisaStatus.NONE
    assert session.recommended_for == session.profile


def test_two_sessions_are_kept_apart(catalog):
    chat_model = model([J1, ProfileUpdate()])
    first, second = Session(), Session()
    run_turn(first, "J-1 please", chat_model, catalog)
    run_turn(second, "Hello", chat_model, catalog)
    assert first.profile.visa_type == "J-1"
    assert second.profile.visa_status is VisaStatus.UNSET
    assert second.history == [("user", "Hello"), ("assistant", QUESTIONS[(SPECIALTY, VISA)])]


def test_the_history_keeps_both_sides(catalog):
    session = Session()
    reply = run_turn(session, "Internal medicine.", model([ProfileUpdate(target_specialty="Internal Medicine")]), catalog)
    assert session.history == [("user", "Internal medicine."), ("assistant", reply.reply)]


def test_the_reading_step_sees_the_last_question(catalog):
    chat_model = model([CARDIAC_FIRST, J1])
    session = Session()
    run_turn(session, "one", chat_model, catalog)
    context = turn._reading_context(session, "J-1")
    assert QUESTIONS[(VISA,)] in context
    assert "specialty=Internal Medicine" in context
    assert "Candidate message: J-1" in context


def test_an_invalid_reading_is_an_invalid_model_output(catalog):
    chat_model = model([ValueError("bad json")])
    with pytest.raises(InvalidModelOutputError):
        run_turn(Session(), "hello", chat_model, catalog)


def test_a_failed_turn_adds_nothing_to_the_history(catalog):
    session = Session()
    with pytest.raises(InvalidModelOutputError):
        run_turn(session, "hello", model([ValueError("bad json")]), catalog)
    assert session.history == []
