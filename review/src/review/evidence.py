"""Sentences of a rationale and the evidence they are checked against."""

import re

from agent.catalog import Catalog
from agent.models import CandidateProfile, Recommendation

# A sentence ends at . ! or ? followed by a space. Program ids such as PRG-001 and values such as 11.2%
# contain a dot or digits but never ". " so they stay whole.
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE_END.split(text.strip()) if part.strip()]


def candidate_text(candidate: CandidateProfile) -> str:
    visa = candidate.visa_need or "none (no visa sponsorship needed)"
    lines = [
        f"Target specialty: {candidate.target_specialty}",
        f"Research background: {candidate.research_summary}",
        f"Visa need: {visa}",
    ]
    if candidate.preferred_state:
        lines.append(f"Preferred state: {candidate.preferred_state}")
    return "\n".join(lines)


def evidence_for(recommendation: Recommendation, candidate: CandidateProfile, catalog: Catalog) -> dict[str, str]:
    """Labeled evidence texts: the candidate, the program record, each cited publication."""
    program = catalog.get_program(recommendation.program_id)
    visas = ", ".join(program.visa_types) or "none"
    evidence = {
        "CANDIDATE": candidate_text(candidate),
        program.id: (
            f"{program.institution}. Specialty: {program.specialty}. Accepted visa types: {visas}. "
            f"Tier: {program.tier}. Location: {program.city}, {program.state}. Research areas: {program.research_areas}."
        ),
    }
    own = {pub.id: pub for pub in catalog.publications_for(program.id)}
    for source_id in recommendation.source_ids:
        publication = own.get(source_id)
        if publication:
            evidence[publication.id] = f"{publication.title}. {publication.abstract}"
    return evidence


def normalize(text: str) -> str:
    return " ".join(text.lower().split())
