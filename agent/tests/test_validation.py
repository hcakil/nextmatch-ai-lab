import pytest
from pydantic import ValidationError

from agent.catalog import Catalog
from agent.models import (
    CandidateProfile,
    ModelAnswer,
    Recommendation,
    RecommendationDraft,
    RecommendationResult,
)
from agent.validation import validate_answer
from tests.test_catalog import make_program, make_publication


@pytest.fixture
def catalog() -> Catalog:
    programs = [
        make_program("PRG-A", "Internal Medicine", "heart failure", visa_types=["J-1", "H-1B"]),
        make_program("PRG-B", "Internal Medicine", "diabetes care", visa_types=["H-1B"]),
        make_program("PRG-C", "Internal Medicine", "hospital medicine", visa_types=[]),
    ]
    publications = [
        make_publication("SYN-1", "PRG-A"),
        make_publication("SYN-2", "PRG-B"),
    ]
    return Catalog(programs, publications)


def candidate(visa_need="J-1") -> CandidateProfile:
    return CandidateProfile(
        target_specialty="Internal Medicine",
        research_summary="Two years of heart failure research.",
        visa_need=visa_need,
    )


def draft(program_id, sources=None, rationale="Fits the research background.") -> RecommendationDraft:
    return RecommendationDraft(
        program_id=program_id, rationale=rationale, source_ids=sources or [program_id]
    )


def test_candidate_without_specialty_names_the_field():
    with pytest.raises(ValidationError, match="target_specialty"):
        CandidateProfile(research_summary="x", visa_need=None)


def test_candidate_must_state_the_visa_need_even_if_none():
    with pytest.raises(ValidationError, match="visa_need"):
        CandidateProfile(target_specialty="Neurology", research_summary="x")
    ok = CandidateProfile(target_specialty="Neurology", research_summary="x", visa_need=None)
    assert ok.visa_need is None


def test_draft_needs_at_least_one_source():
    with pytest.raises(ValidationError, match="source_ids"):
        RecommendationDraft(program_id="PRG-A", rationale="x", source_ids=[])


def test_valid_answer_keeps_order_and_assigns_ranks(catalog):
    answer = ModelAnswer(
        recommendations=[draft("PRG-A", ["PRG-A", "SYN-1"])]
    )
    result = validate_answer(answer, candidate(), catalog)
    assert [(r.program_id, r.rank) for r in result.recommendations] == [("PRG-A", 1)]
    assert result.rejected == []
    assert result.reason is None


def test_unknown_program_is_rejected(catalog):
    answer = ModelAnswer(recommendations=[draft("PRG-999")])
    result = validate_answer(answer, candidate(), catalog)
    assert result.recommendations == []
    assert "PRG-999" in result.rejected[0].reason


def test_visa_mismatch_is_rejected(catalog):
    answer = ModelAnswer(recommendations=[draft("PRG-B"), draft("PRG-C")])
    result = validate_answer(answer, candidate("J-1"), catalog)
    assert result.recommendations == []
    assert [r.program_id for r in result.rejected] == ["PRG-B", "PRG-C"]
    assert "J-1" in result.rejected[0].reason


def test_visa_check_ignores_case(catalog):
    answer = ModelAnswer(recommendations=[draft("PRG-B")])
    result = validate_answer(answer, candidate("h-1b"), catalog)
    assert [r.program_id for r in result.recommendations] == ["PRG-B"]


def test_no_visa_need_accepts_programs_without_visa_support(catalog):
    answer = ModelAnswer(recommendations=[draft("PRG-C")])
    result = validate_answer(answer, candidate(visa_need=None), catalog)
    assert [r.program_id for r in result.recommendations] == ["PRG-C"]


def test_source_from_another_program_is_rejected(catalog):
    answer = ModelAnswer(recommendations=[draft("PRG-A", ["SYN-2"])])
    result = validate_answer(answer, candidate(), catalog)
    assert result.recommendations == []
    assert "SYN-2" in result.rejected[0].reason


def test_invented_source_is_rejected(catalog):
    answer = ModelAnswer(recommendations=[draft("PRG-A", ["SYN-9999"])])
    result = validate_answer(answer, candidate(), catalog)
    assert "SYN-9999" in result.rejected[0].reason


def test_duplicate_program_is_rejected(catalog):
    answer = ModelAnswer(recommendations=[draft("PRG-A"), draft("PRG-A")])
    result = validate_answer(answer, candidate(), catalog)
    assert len(result.recommendations) == 1
    assert "already recommended" in result.rejected[0].reason


def test_ranks_are_rebuilt_without_gaps_after_a_rejection(catalog):
    answer = ModelAnswer(recommendations=[draft("PRG-999"), draft("PRG-A")])
    result = validate_answer(answer, candidate(), catalog)
    assert [(r.program_id, r.rank) for r in result.recommendations] == [("PRG-A", 1)]


def test_empty_answer_keeps_the_models_reason(catalog):
    answer = ModelAnswer(recommendations=[], no_match_reason="No dermatology programs.")
    result = validate_answer(answer, candidate(), catalog)
    assert result.recommendations == []
    assert result.reason == "No dermatology programs."


def test_everything_rejected_gives_a_reason(catalog):
    answer = ModelAnswer(recommendations=[draft("PRG-999")])
    result = validate_answer(answer, candidate(), catalog)
    assert result.reason == "No recommendation passed validation."


def test_result_model_rejects_gaps_in_ranks():
    rec = lambda rank: Recommendation(
        program_id=f"PRG-{rank}", rank=rank, rationale="x", source_ids=["PRG-1"]
    )
    with pytest.raises(ValidationError, match="ranks"):
        RecommendationResult(recommendations=[rec(1), rec(3)])
