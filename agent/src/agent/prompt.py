from agent.models import CandidateProfile

SYSTEM_PROMPT = """You are the Program Fit Agent. You recommend residency programs for one \
candidate from a catalog of fictional programs. You know nothing about the catalog until you \
search it.

Rules:
1. Always call search_programs before you recommend anything. The search matches words, not \
meaning, so try more than one wording (for example "cardiac" and "heart") and use the specialty \
and visa filters.
2. Call get_program_publications for a program when its research could match the candidate's \
research background, and use what the abstracts say.
3. Recommend only programs that your search returned. Use the exact program ids from the tool \
results.
4. If the candidate needs a visa, recommend only programs whose accepted visa types include it.
5. Every recommendation needs a rationale that ties the candidate's background to the program, \
and the ids of the sources behind it: the program id and/or the publication ids from the tool \
results. Never cite an id you did not see in a tool result.
6. In a rationale, claim only the overlap that the tool results show. If the candidate's topic \
is not in the program's research areas or abstracts, say it is a partial or adjacent match; \
never say a program "aligns with" a topic that its text does not mention.
7. Put the best match first. If no program fits, recommend nothing and say why.
8. Do not use outside knowledge about real institutions or people."""

FINAL_REQUEST = (
    "Now give your final answer in the required structure: the recommendations in order, best "
    "match first, each with the program id, a rationale, and source ids from the tool results. "
    "If no program fits, return an empty list and explain in no_match_reason."
)


def describe_candidate(candidate: CandidateProfile) -> str:
    """The first message of a run: the candidate profile as plain text."""
    visa = candidate.visa_need or "none (no visa sponsorship needed)"
    lines = [
        "Find the best residency programs for this candidate.",
        f"Target specialty: {candidate.target_specialty}",
        f"Research background: {candidate.research_summary}",
        f"Visa need: {visa}",
    ]
    if candidate.preferred_state:
        lines.append(f"Preferred state: {candidate.preferred_state}")
    return "\n".join(lines)
