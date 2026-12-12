import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agent import llm
from agent.catalog import Catalog
from agent.graph import InvalidModelOutputError, build_graph, run_agent
from agent.llm import MissingCredentialsError, load_model
from agent.models import CandidateProfile, ModelAnswer, RecommendationDraft
from tests.fakes import ScriptedChatModel, tool_call_message
from tests.helpers import make_program, make_publication


@pytest.fixture
def catalog() -> Catalog:
    programs = [
        make_program("PRG-A", "Internal Medicine", "heart failure and remote monitoring",
                     visa_types=["J-1"]),
        make_program("PRG-B", "Pediatrics", "pediatric asthma", visa_types=["J-1"]),
    ]
    return Catalog(programs, [make_publication("SYN-1", "PRG-A")])


@pytest.fixture
def candidate() -> CandidateProfile:
    return CandidateProfile(
        target_specialty="Internal Medicine",
        research_summary="Two years of heart failure research.",
        visa_need="J-1",
    )


def good_answer() -> ModelAnswer:
    return ModelAnswer(
        recommendations=[
            RecommendationDraft(
                program_id="PRG-A",
                rationale="Heart failure research matches the candidate's background.",
                source_ids=["PRG-A", "SYN-1"],
            )
        ]
    )


def searching_model(final_answer) -> ScriptedChatModel:
    return ScriptedChatModel(
        replies=[
            tool_call_message("search_programs", {"query": "heart failure"}, "call_1"),
            tool_call_message("get_program_publications", {"program_id": "PRG-A"}, "call_2"),
            AIMessage(content="I have what I need."),
        ],
        final_answer=final_answer,
    )


def test_run_returns_a_validated_result(catalog, candidate):
    result = run_agent(candidate, catalog, searching_model(good_answer()))
    assert [(r.program_id, r.rank) for r in result.recommendations] == [("PRG-A", 1)]
    assert result.rejected == []


def test_tool_calls_are_traced_in_order_with_arguments(catalog, candidate):
    result = run_agent(candidate, catalog, searching_model(good_answer()))
    assert [(c.name, c.args) for c in result.tool_calls] == [
        ("search_programs", {"query": "heart failure"}),
        ("get_program_publications", {"program_id": "PRG-A"}),
    ]


def test_tools_really_run_against_the_catalog(catalog, candidate):
    graph = build_graph(searching_model(good_answer()), catalog)
    state = graph.invoke({"messages": [HumanMessage("go")], "answer": None})
    tool_texts = [m.content for m in state["messages"] if isinstance(m, ToolMessage)]
    assert "Program id: PRG-A" in tool_texts[0]
    assert "Publication id: SYN-1" in tool_texts[1]


def test_an_invalid_final_answer_raises_and_returns_no_result(catalog, candidate):
    model = searching_model(ValueError("not the required structure"))
    with pytest.raises(InvalidModelOutputError, match="invalid"):
        run_agent(candidate, catalog, model)


def test_an_unknown_program_is_dropped_and_reported(catalog, candidate):
    answer = ModelAnswer(
        recommendations=[
            RecommendationDraft(program_id="PRG-999", rationale="Made up.", source_ids=["PRG-999"]),
            good_answer().recommendations[0],
        ]
    )
    result = run_agent(candidate, catalog, searching_model(answer))
    assert [r.program_id for r in result.recommendations] == ["PRG-A"]
    assert result.recommendations[0].rank == 1
    assert result.rejected[0].program_id == "PRG-999"


def test_a_specialty_with_no_program_gives_an_empty_list_and_a_reason(catalog):
    candidate = CandidateProfile(
        target_specialty="Dermatology", research_summary="Skin research.", visa_need=None
    )
    model = ScriptedChatModel(
        replies=[
            tool_call_message("search_programs", {"query": "dermatology"}),
            AIMessage(content="Nothing found."),
        ],
        final_answer=ModelAnswer(recommendations=[], no_match_reason="No dermatology program."),
    )
    result = run_agent(candidate, catalog, model)
    assert result.recommendations == []
    assert result.reason == "No dermatology program."
    assert [c.name for c in result.tool_calls] == ["search_programs"]


def test_a_run_without_any_tool_call_has_an_empty_trace(catalog, candidate):
    model = ScriptedChatModel(
        replies=[AIMessage(content="I already know.")], final_answer=good_answer()
    )
    assert run_agent(candidate, catalog, model).tool_calls == []


def test_missing_key_stops_before_any_request_and_prints_no_key(monkeypatch):
    monkeypatch.setattr(llm, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(MissingCredentialsError) as error:
        load_model()
    assert "GEMINI_API_KEY" in str(error.value)
