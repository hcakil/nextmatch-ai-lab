"""The reviewer agent: one verdict per sentence of a rationale, with the rules checked in code."""

from agent.catalog import Catalog
from agent.models import CandidateProfile, Recommendation
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig

from review.evidence import evidence_for, normalize, split_sentences
from review.models import CheckedSentence, RecommendationReview, ReviewDraft

REVIEW_PROMPT = """You are a reviewer. You check one recommendation of a residency program for a \
candidate, one sentence at a time, against the evidence you are given and nothing else. Do not use \
outside knowledge.

For each numbered sentence of the rationale give one verdict:
- supported: the evidence shows that the sentence is true, and what the sentence concludes follows \
from it.
- partly: part of the sentence is shown by the evidence and the rest is not shown, or a stated \
conclusion or reason does not follow from the facts. A true fact offered as a reason that does not \
apply is partly: for example, a program that accepts a visa is not a reason that "fits" a \
candidate who needs no visa.
- unsupported: the evidence does not show the sentence, or contradicts it (a wrong number, a visa \
the program does not accept, a place, a tier, a result the abstract does not report).

For supported and partly, give a quote: a passage copied exactly from one evidence text, short, \
that you relied on. For unsupported, the quote may be empty. Give a short reason for every verdict. \
Return exactly one verdict for every number, in order. A statement that something is missing from \
the program's text is supported when the evidence indeed does not mention it. Be strict about \
numbers and causal words: an association is not a cause."""


class InvalidReviewError(RuntimeError):
    """The reviewer's answer does not fit the structure or does not cover the sentences exactly."""


def _build_request(sentences: list[str], evidence: dict[str, str]) -> str:
    blocks = [f"[{label}]\n{text}" for label, text in evidence.items()]
    numbered = [f"{number}. {sentence}" for number, sentence in enumerate(sentences, start=1)]
    return "EVIDENCE\n\n" + "\n\n".join(blocks) + "\n\nRATIONALE SENTENCES\n\n" + "\n".join(numbered)


def check_draft(draft: ReviewDraft, sentences: list[str], evidence: dict[str, str]) -> list[CheckedSentence]:
    """Apply the rules: one verdict per sentence; a verdict other than unsupported needs a quote found in the evidence."""
    numbers = sorted(item.number for item in draft.verdicts)
    if numbers != list(range(1, len(sentences) + 1)):
        raise InvalidReviewError(f"expected verdicts for sentences 1 to {len(sentences)}, got {numbers}")
    haystack = [normalize(text) for text in evidence.values()]
    by_number = {item.number: item for item in draft.verdicts}
    checked = []
    for number, sentence in enumerate(sentences, start=1):
        item = by_number[number]
        verdict, quote, original = item.verdict, (item.quote or "").strip() or None, None
        if verdict != "unsupported":
            if quote is None or not any(normalize(quote) in text for text in haystack):
                verdict, original = "unsupported", item.verdict
        checked.append(
            CheckedSentence(
                number=number,
                sentence=sentence,
                verdict=verdict,
                quote=quote,
                reason=item.reason,
                model_verdict=original,
            )
        )
    return checked


def review_recommendation(
    recommendation: Recommendation,
    candidate: CandidateProfile,
    catalog: Catalog,
    model: BaseChatModel,
    config: RunnableConfig | None = None,
) -> RecommendationReview:
    sentences = split_sentences(recommendation.rationale)
    evidence = evidence_for(recommendation, candidate, catalog)
    structured = model.with_structured_output(ReviewDraft)
    messages = [SystemMessage(REVIEW_PROMPT), HumanMessage(_build_request(sentences, evidence))]
    try:
        draft = structured.invoke(messages, config=config)
    except ValueError as error:  # a schema or parse failure; network errors are not hidden as invalid output
        raise InvalidReviewError(f"The reviewer's answer was invalid: {error}") from error
    if not isinstance(draft, ReviewDraft):
        raise InvalidReviewError("The reviewer's answer was invalid: no structured answer.")
    return RecommendationReview(program_id=recommendation.program_id, sentences=check_draft(draft, sentences, evidence))
