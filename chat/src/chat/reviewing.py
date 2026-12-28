"""Optional review of a recommendation turn (CHAT_REVIEW=1): the reviewer's verdicts become a note.

The reviewer is an extra. If it fails, the turn still returns its recommendations. The note shows the agent's
own sentence and the verdict; the reviewer's reason is kept in the response field and never put in the reply text.
"""

import logging

from agent.catalog import Catalog
from agent.llm import MissingCredentialsError
from agent.models import CandidateProfile, RecommendationResult
from google.genai import errors as genai_errors
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.runnables import RunnableConfig
from pydantic import BaseModel
from review.reviewer import InvalidReviewError, review_recommendation

logger = logging.getLogger("chat")

REVIEW_FAILURES = (InvalidReviewError, MissingCredentialsError, ConnectionError, TimeoutError, genai_errors.APIError)

VERDICT_TEXT = {"partly": "only partly supported by the catalog", "unsupported": "not supported by the catalog"}


class ReviewNote(BaseModel):
    program_id: str
    sentence: str
    verdict: str  # partly | unsupported
    reason: str


def review_notes(
    result: RecommendationResult,
    candidate: CandidateProfile,
    catalog: Catalog,
    model: BaseChatModel,
    config: RunnableConfig | None = None,
) -> list[ReviewNote] | None:
    """One note per sentence that is not supported; an empty list when all are. None when the review failed."""
    notes = []
    try:
        for item in result.recommendations:
            review = review_recommendation(item, candidate, catalog, model, config)
            notes += [
                ReviewNote(program_id=review.program_id, sentence=s.sentence, verdict=s.verdict, reason=s.reason)
                for s in review.sentences
                if s.verdict != "supported"
            ]
    except REVIEW_FAILURES as error:
        logger.error("review failed: %s", type(error).__name__)  # the type only, never message text
        return None
    return notes


def note_text(notes: list[ReviewNote]) -> str:
    if not notes:
        return ""
    lines = ["", "Review of the reasons above against the catalog:"]
    lines += [f'- {n.program_id}: "{n.sentence}" is {VERDICT_TEXT[n.verdict]}.' for n in notes]
    return "\n".join(lines)
