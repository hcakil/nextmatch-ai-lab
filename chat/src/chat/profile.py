"""The candidate profile built over a conversation.

Everything here is plain code: what the model read out of a message (`ProfileUpdate`), how it is
merged into the profile, what is still missing, and the fixed question for it. No model is called.
"""

from dataclasses import dataclass, replace
from enum import Enum

from agent.models import CandidateProfile
from pydantic import BaseModel

NOT_STATED = "Not stated by the candidate."

SPECIALTY = "specialty"
VISA = "visa"

QUESTIONS = {
    (SPECIALTY,): "Which specialty are you applying for?",
    (VISA,): "Do you need visa sponsorship? If so, which visa type (for example J-1 or H-1B)?",
    (SPECIALTY, VISA): (
        "Which specialty are you applying for, and do you need visa sponsorship? "
        "If so, which visa type (for example J-1 or H-1B)?"
    ),
}


class VisaStatus(Enum):
    UNSET = "unset"  # not stated yet: blocks a recommendation
    NONE = "none"  # stated: no visa needed
    REQUIRED = "required"  # stated: a visa type is needed


@dataclass(frozen=True)
class Profile:
    specialty: str | None = None
    research_summary: str | None = None
    preferred_state: str | None = None
    visa_status: VisaStatus = VisaStatus.UNSET
    visa_type: str | None = None  # set only when visa_status is REQUIRED


class ProfileUpdate(BaseModel):
    """What the model read out of one message. Absent or blank values mean "nothing said"."""

    target_specialty: str | None = None
    research_summary: str | None = None
    preferred_state: str | None = None
    # True only when the user said something about visas. Without it, visa_need is ignored, so
    # "not asked yet" can never turn into "no visa needed".
    mentioned_visa: bool = False
    visa_need: str | None = None  # None or blank with mentioned_visa means "no visa needed"


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def merge(profile: Profile, update: ProfileUpdate) -> Profile:
    """A stated value replaces the old one; an absent one keeps it."""
    changes: dict[str, object] = {}
    for field, value in (
        ("specialty", update.target_specialty),
        ("research_summary", update.research_summary),
        ("preferred_state", update.preferred_state),
    ):
        value = _clean(value)
        if value is not None:
            changes[field] = value
    if update.mentioned_visa:
        visa_type = _clean(update.visa_need)
        if visa_type is None:
            changes["visa_status"] = VisaStatus.NONE
            changes["visa_type"] = None
        else:
            changes["visa_status"] = VisaStatus.REQUIRED
            changes["visa_type"] = visa_type
    return replace(profile, **changes)


def missing(profile: Profile) -> tuple[str, ...]:
    """The fields that block a recommendation. The research summary and the state never do."""
    result = []
    if profile.specialty is None:
        result.append(SPECIALTY)
    if profile.visa_status is VisaStatus.UNSET:
        result.append(VISA)
    return tuple(result)


def question_for(fields: tuple[str, ...]) -> str:
    """The fixed question for the missing fields; two missing fields give one message."""
    if fields not in QUESTIONS:
        raise ValueError(f"no question for fields: {fields!r}")
    return QUESTIONS[fields]


def describe(profile: Profile) -> str:
    """The profile as one line of text for a model."""
    visa = {
        VisaStatus.UNSET: "not stated",
        VisaStatus.NONE: "none needed",
        VisaStatus.REQUIRED: profile.visa_type,
    }[profile.visa_status]
    return (
        f"specialty={profile.specialty or 'not stated'}, visa={visa}, "
        f"state={profile.preferred_state or 'not stated'}"
    )


def to_candidate(profile: Profile) -> CandidateProfile:
    """The agent's input. Only a complete profile can be turned into one."""
    still_missing = missing(profile)
    if still_missing:
        raise ValueError(f"profile is incomplete: {', '.join(still_missing)}")
    assert profile.specialty is not None
    return CandidateProfile(
        target_specialty=profile.specialty,
        research_summary=profile.research_summary or NOT_STATED,
        visa_need=profile.visa_type if profile.visa_status is VisaStatus.REQUIRED else None,
        preferred_state=profile.preferred_state,
    )
