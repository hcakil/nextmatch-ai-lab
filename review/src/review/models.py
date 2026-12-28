from typing import Literal

from pydantic import BaseModel, Field

Verdict = Literal["supported", "partly", "unsupported"]


class SentenceVerdict(BaseModel):
    """One verdict as the model returns it."""

    number: int = Field(ge=1)
    verdict: Verdict
    quote: str | None = None  # a passage of the evidence the verdict relies on
    reason: str = Field(min_length=1)


class ReviewDraft(BaseModel):
    """The structured answer asked from the reviewer model."""

    verdicts: list[SentenceVerdict]


class CheckedSentence(BaseModel):
    """A sentence after the rules in code. `model_verdict` is set only when code changed the verdict."""

    number: int = Field(ge=1)
    sentence: str
    verdict: Verdict
    quote: str | None = None
    reason: str
    model_verdict: Verdict | None = None


class RecommendationReview(BaseModel):
    program_id: str
    sentences: list[CheckedSentence]

    @property
    def flagged(self) -> bool:
        return any(item.verdict != "supported" for item in self.sentences)
