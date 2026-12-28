from agent.models import CandidateProfile, ModelAnswer, RecommendationDraft
from review.models import ReviewDraft, SentenceVerdict
from review.supervisor import next_worker, run_supervised

from .fakes import ScriptedModel

CANDIDATE = CandidateProfile(
    target_specialty="Internal Medicine",
    research_summary="Heart failure outcomes and remote patient monitoring.",
    visa_need="J-1",
)


def draft(count):
    return ReviewDraft(
        verdicts=[SentenceVerdict(number=n, verdict="supported", quote="heart failure outcomes", reason="shown") for n in range(1, count + 1)]
    )


def answer(*program_ids):
    return ModelAnswer(
        recommendations=[
            RecommendationDraft(program_id=pid, rationale="Research areas include heart failure outcomes.", source_ids=[pid])
            for pid in program_ids
        ]
    )


def test_the_recommendations_are_exactly_the_agents_and_each_one_is_reviewed(catalog):
    model = ScriptedModel(answer=answer("PRG-001", "PRG-002"), drafts=[draft(1), draft(1)])
    out = run_supervised(CANDIDATE, catalog, model)
    assert [r.program_id for r in out.result.recommendations] == ["PRG-001", "PRG-002"]
    assert [r.program_id for r in out.review] == ["PRG-001", "PRG-002"]
    assert model.review_calls == 2


def test_no_recommendation_means_no_review_and_no_reviewer_call(catalog):
    model = ScriptedModel(answer=ModelAnswer(recommendations=[], no_match_reason="Nothing fits."), drafts=[])
    out = run_supervised(CANDIDATE, catalog, model)
    assert out.result.recommendations == [] and out.review == []
    assert model.review_calls == 0


def test_a_recommendation_rejected_by_validation_is_not_reviewed(catalog):
    model = ScriptedModel(answer=answer("PRG-001", "PRG-404"), drafts=[draft(1)])
    out = run_supervised(CANDIDATE, catalog, model)
    assert [r.program_id for r in out.result.recommendations] == ["PRG-001"]
    assert model.review_calls == 1


def test_routing_is_decided_from_the_state_alone(catalog):
    from agent.models import Recommendation, RecommendationResult

    one = RecommendationResult(recommendations=[Recommendation(program_id="PRG-001", rank=1, rationale="x.", source_ids=["PRG-001"])])
    empty = RecommendationResult(recommendations=[], reason="none")
    assert next_worker({"candidate": CANDIDATE, "result": None, "review": None}) == "recommender"
    assert next_worker({"candidate": CANDIDATE, "result": one, "review": None}) == "reviewer"
    assert next_worker({"candidate": CANDIDATE, "result": one, "review": []}) == "__end__"
    assert next_worker({"candidate": CANDIDATE, "result": empty, "review": None}) == "__end__"
