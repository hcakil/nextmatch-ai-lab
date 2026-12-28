import pytest
from agent.models import CandidateProfile, Recommendation
from review.evidence import evidence_for, split_sentences
from review.models import ReviewDraft, SentenceVerdict
from review.reviewer import InvalidReviewError, check_draft, review_recommendation

from .fakes import ScriptedModel

CAND009 = CandidateProfile(
    target_specialty="General Surgery",
    research_summary="Outcomes of emergency general surgery in rural critical access hospitals.",
    visa_need=None,
)
REC = Recommendation(
    program_id="PRG-009",
    rank=1,
    rationale="Program PRG-009 lists research areas in rural surgical access and emergency general surgery. "
    "It accepts J-1 visas, which fits your lack of visa needs.",
    source_ids=["PRG-009", "SYN-1013"],
)


def verdict(number, kind="supported", quote="rural surgical access", reason="shown"):
    return SentenceVerdict(number=number, verdict=kind, quote=quote, reason=reason)


def test_split_keeps_ids_and_decimals_whole():
    parts = split_sentences("PRG-001 had 11.2% vs 17.8%. It accepts J-1 visas, which fits. Done!")
    assert parts == ["PRG-001 had 11.2% vs 17.8%.", "It accepts J-1 visas, which fits.", "Done!"]


def test_evidence_holds_candidate_program_and_cited_publications_only(catalog):
    evidence = evidence_for(REC, CAND009, catalog)
    assert list(evidence) == ["CANDIDATE", "PRG-009", "SYN-1013"]
    assert "Accepted visa types: J-1" in evidence["PRG-009"]
    assert "none (no visa sponsorship needed)" in evidence["CANDIDATE"]
    other = REC.model_copy(update={"source_ids": ["PRG-009", "SYN-1001"]})  # a paper of another program
    assert "SYN-1001" not in evidence_for(other, CAND009, catalog)


def test_a_supported_sentence_with_a_quote_in_the_evidence_stays_supported(catalog):
    evidence = evidence_for(REC, CAND009, catalog)
    sentences = split_sentences(REC.rationale)
    checked = check_draft(ReviewDraft(verdicts=[verdict(1, quote="Rural Surgical  Access"), verdict(2, "partly", "Accepted visa types: J-1")]), sentences, evidence)
    assert [item.verdict for item in checked] == ["supported", "partly"]  # case and spaces do not matter
    assert all(item.model_verdict is None for item in checked)


def test_a_quote_that_is_not_in_the_evidence_makes_the_sentence_unsupported(catalog):
    evidence = evidence_for(REC, CAND009, catalog)
    draft = ReviewDraft(verdicts=[verdict(1), verdict(2, quote="accepts J-1 and H-1B visas")])
    checked = check_draft(draft, split_sentences(REC.rationale), evidence)
    assert checked[1].verdict == "unsupported"
    assert checked[1].model_verdict == "supported"  # what the model said is kept


def test_supported_or_partly_without_a_quote_becomes_unsupported(catalog):
    evidence = evidence_for(REC, CAND009, catalog)
    for quote in (None, "", "   "):
        draft = ReviewDraft(verdicts=[verdict(1, quote=quote), verdict(2, "partly", quote)])
        checked = check_draft(draft, split_sentences(REC.rationale), evidence)
        assert [item.verdict for item in checked] == ["unsupported", "unsupported"]


def test_an_unsupported_verdict_needs_no_quote(catalog):
    evidence = evidence_for(REC, CAND009, catalog)
    draft = ReviewDraft(verdicts=[verdict(1), verdict(2, "unsupported", None)])
    checked = check_draft(draft, split_sentences(REC.rationale), evidence)
    assert checked[1].verdict == "unsupported" and checked[1].model_verdict is None


@pytest.mark.parametrize(
    "numbers",
    [[1], [2], [1, 3], [1, 2, 2], [1, 2, 3], []],
)
def test_the_verdicts_must_cover_the_sentences_exactly(catalog, numbers):
    evidence = evidence_for(REC, CAND009, catalog)
    draft = ReviewDraft(verdicts=[verdict(n) for n in numbers])
    with pytest.raises(InvalidReviewError):
        check_draft(draft, split_sentences(REC.rationale), evidence)


def test_review_is_flagged_when_any_sentence_is_not_supported(catalog):
    model = ScriptedModel(drafts=[ReviewDraft(verdicts=[verdict(1), verdict(2, "partly", "Accepted visa types: J-1")])])
    review = review_recommendation(REC, CAND009, catalog, model)
    assert review.flagged and review.program_id == "PRG-009"
    clean = ScriptedModel(drafts=[ReviewDraft(verdicts=[verdict(1), verdict(2, quote="Accepted visa types: J-1")])])
    assert not review_recommendation(REC, CAND009, catalog, clean).flagged


def test_the_request_numbers_the_sentences_and_includes_the_evidence(catalog):
    seen = []

    class Spy(ScriptedModel):
        def with_structured_output(self, schema, **kwargs):
            from langchain_core.runnables import RunnableLambda

            def produce(messages):
                seen.extend(messages)
                return ReviewDraft(verdicts=[verdict(1), verdict(2)])

            return RunnableLambda(produce)

    review_recommendation(REC, CAND009, catalog, Spy())
    text = seen[1].content
    assert "1. Program PRG-009 lists" in text and "2. It accepts J-1 visas" in text
    assert "[SYN-1013]" in text and "[CANDIDATE]" in text and "[PRG-009]" in text


def test_a_schema_failure_is_an_invalid_review_but_a_network_error_is_not_hidden(catalog):
    with pytest.raises(InvalidReviewError):
        review_recommendation(REC, CAND009, catalog, ScriptedModel(drafts=[ValueError("bad json")]))
    with pytest.raises(ConnectionError):
        review_recommendation(REC, CAND009, catalog, ScriptedModel(drafts=[ConnectionError("down")]))
