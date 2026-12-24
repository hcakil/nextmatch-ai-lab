from agent.models import ModelAnswer, Recommendation, RecommendationDraft, RecommendationResult
from chat.followup import (
    FOLLOW_UP_PROMPT,
    UNVERIFIED_REPLY,
    build_chat_tools,
    follow_up,
    unverified_ids,
)
from chat.profile import Profile, ProfileUpdate, VisaStatus
from chat.session import ANSWER, RECOMMENDATIONS, Session
from chat.turn import run_turn
from langchain_core.messages import AIMessage, ToolMessage

from .fakes import ScriptedChatModel


def call(name, args, call_id="call_1"):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


def after_recommendation():
    """A session that already received PRG-001 with its two sources."""
    profile = Profile(specialty="Internal Medicine", visa_status=VisaStatus.REQUIRED, visa_type="J-1")
    result = RecommendationResult(
        recommendations=[
            Recommendation(program_id="PRG-001", rank=1, rationale="Fits.", source_ids=["SYN-1001", "SYN-1002"])
        ]
    )
    return Session(
        profile=profile,
        recommended_for=profile,
        last_result=result,
        history=[("user", "Internal medicine, J-1."), ("assistant", "Recommended programs: PRG-001")],
        seen_ids={"PRG-001", "SYN-1001", "SYN-1002"},
    )


def ask(catalog, replies, message="Why the first one?", session=None):
    model = ScriptedChatModel(replies=replies)
    session = session or after_recommendation()
    return follow_up(session, message, model, catalog), model, session


# --- the answer


def test_a_why_question_is_answered_with_ids_of_the_session(catalog):
    reply, _, _ = ask(catalog, [AIMessage(content="PRG-001 fits, see SYN-1001.")])
    assert reply.status == ANSWER
    assert reply.reply == "PRG-001 fits, see SYN-1001."
    assert reply.tool_calls == []
    assert reply.unverified_ids == []


def test_the_model_gets_the_history_the_recommendations_and_the_question(catalog):
    _, model, _ = ask(catalog, [AIMessage(content="ok")], message="Why the first one?")
    messages = model.seen[0]
    assert "PRG-001" in messages[0].content  # the recommendations already given
    assert "specialty=Internal Medicine" in messages[0].content
    assert [m.content for m in messages[1:3]] == ["Internal medicine, J-1.", "Recommended programs: PRG-001"]
    assert messages[-1].content == "Why the first one?"


def test_a_program_in_a_state_uses_the_state_tool(catalog):
    replies = [
        call("list_programs_by_state", {"state_code": "OH"}),
        AIMessage(content="Yes, PRG-003 is in Ohio."),
    ]
    reply, model, session = ask(catalog, replies, message="Any program in Ohio?")
    assert reply.reply == "Yes, PRG-003 is in Ohio."
    assert reply.tool_calls == ["list_programs_by_state"]
    assert "PRG-003" in session.seen_ids
    tool_results = [m for m in model.seen[1] if isinstance(m, ToolMessage)]
    assert "Program id: PRG-003" in tool_results[0].content


def test_ids_from_a_tool_result_count_as_seen_in_later_follow_ups(catalog):
    session = after_recommendation()
    ask(catalog, [call("list_programs_by_state", {"state_code": "OH"}), AIMessage(content="PRG-003.")], session=session)
    reply, _, _ = ask(catalog, [AIMessage(content="Back to PRG-003.")], session=session)
    assert reply.reply == "Back to PRG-003."


# --- the id check


def test_an_invented_id_is_replaced_by_the_fixed_reply(catalog):
    reply, _, _ = ask(catalog, [AIMessage(content="Try PRG-999, it is great.")])
    assert reply.reply == UNVERIFIED_REPLY
    assert reply.unverified_ids == ["PRG-999"]
    assert reply.status == ANSWER


def test_a_real_program_the_session_never_saw_is_replaced(catalog):
    reply, _, _ = ask(catalog, [AIMessage(content="Look at PRG-010.")])
    assert reply.reply == UNVERIFIED_REPLY
    assert reply.unverified_ids == ["PRG-010"]


def test_a_real_publication_the_session_never_saw_is_replaced(catalog):
    reply, _, _ = ask(catalog, [AIMessage(content="PRG-001 and SYN-1014.")])
    assert reply.reply == UNVERIFIED_REPLY
    assert reply.unverified_ids == ["SYN-1014"]


def test_an_empty_answer_is_replaced(catalog):
    reply, _, _ = ask(catalog, [AIMessage(content="   ")])
    assert reply.reply == UNVERIFIED_REPLY
    assert reply.unverified_ids == []


def test_unverified_ids_lists_each_bad_id_once_in_order():
    known = {"PRG-001", "PRG-002", "SYN-1001"}
    seen = {"PRG-001"}
    text = "PRG-002, PRG-001, PRG-002, SYN-1001, PRG-404."
    assert unverified_ids(text, known, seen) == ["PRG-002", "SYN-1001", "PRG-404"]


def test_text_without_ids_passes():
    assert unverified_ids("No ids here, PRG- or SYN-x.", set(), set()) == []


# --- the tool limit


def test_the_tool_calls_stop_at_the_limit(catalog):
    searches = [call("search_programs", {"query": "heart"}, f"call_{n}") for n in range(7)]
    replies = searches + [AIMessage(content="Here is what I have.")]
    reply, model, _ = ask(catalog, replies)
    assert len(reply.tool_calls) == 6
    assert reply.reply == "Here is what I have."
    final_messages = model.seen[-1]
    assert sum(isinstance(m, ToolMessage) for m in final_messages) == 6
    assert "limit of 6 tool calls" in final_messages[-1].content


# --- the tools


def test_the_state_tool_lists_only_that_state(catalog):
    tool = next(t for t in build_chat_tools(catalog) if t.name == "list_programs_by_state")
    result = tool.invoke({"state_code": "oh"})
    assert "Program id: PRG-003" in result
    assert "PRG-001" not in result


def test_the_state_tool_says_so_when_nothing_matches(catalog):
    tool = next(t for t in build_chat_tools(catalog) if t.name == "list_programs_by_state")
    assert "No programs in state 'ZZ'" in tool.invoke({"state_code": "zz"})


def test_the_chat_tools_are_the_agents_two_plus_the_state_tool(catalog):
    names = [t.name for t in build_chat_tools(catalog)]
    assert names == ["search_programs", "get_program_publications", "list_programs_by_state"]


def test_the_prompt_points_states_to_the_state_tool():
    assert "list_programs_by_state" in FOLLOW_UP_PROMPT


# --- through a whole conversation


def test_a_recommendation_marks_its_ids_as_seen(catalog):
    update = ProfileUpdate(target_specialty="Internal Medicine", mentioned_visa=True, visa_need="J-1")
    answer = ModelAnswer(
        recommendations=[RecommendationDraft(program_id="PRG-001", rationale="Fits.", source_ids=["SYN-1001"])]
    )
    session = Session()
    run_turn(session, "Internal medicine, J-1.", ScriptedChatModel(updates=[update], final_answer=answer), catalog)
    assert session.seen_ids == {"PRG-001", "SYN-1001"}


def test_a_third_message_is_a_follow_up_and_does_not_run_the_agent_again(catalog):
    update = ProfileUpdate(target_specialty="Internal Medicine", mentioned_visa=True, visa_need="J-1")
    answer = ModelAnswer(
        recommendations=[RecommendationDraft(program_id="PRG-001", rationale="Fits.", source_ids=["SYN-1001"])]
    )
    model = ScriptedChatModel(updates=[update, ProfileUpdate()], final_answer=answer)
    session = Session()
    first = run_turn(session, "Internal medicine, J-1.", model, catalog)
    second = run_turn(session, "Why the first one?", model, catalog)
    assert first.status == RECOMMENDATIONS
    assert second.status == ANSWER
    assert model.agent_runs == 1
    assert session.history[-2:] == [("user", "Why the first one?"), ("assistant", second.reply)]


def test_a_bad_tool_call_comes_back_as_text(catalog):
    replies = [
        call("list_programs_by_state", {}),  # the code is missing
        call("no_such_tool", {"x": 1}, "call_2"),
        AIMessage(content="Sorry, I could not look that up."),
    ]
    reply, model, _ = ask(catalog, replies)
    results = [m.content for m in model.seen[-1] if isinstance(m, ToolMessage)]
    assert len(results) == 2
    assert all(text.startswith("Error:") for text in results)
    assert reply.reply == "Sorry, I could not look that up."


def test_an_id_that_only_appeared_in_a_tool_error_is_still_not_in_the_catalog(catalog):
    replies = [
        call("get_program_publications", {"program_id": "PRG-404"}),  # the tool answers "unknown program id"
        AIMessage(content="PRG-404 has papers."),
    ]
    reply, _, session = ask(catalog, replies)
    assert "PRG-404" in session.seen_ids
    assert reply.reply == UNVERIFIED_REPLY
    assert reply.unverified_ids == ["PRG-404"]
