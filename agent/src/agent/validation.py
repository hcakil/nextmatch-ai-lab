from agent.catalog import Catalog, UnknownProgramError
from agent.models import (
    CandidateProfile,
    ModelAnswer,
    Recommendation,
    RecommendationResult,
    RejectedRecommendation,
)


def validate_answer(
    answer: ModelAnswer, candidate: CandidateProfile, catalog: Catalog
) -> RecommendationResult:
    """Keep only the recommendations that obey the rules; report the rest.

    The rules are enforced here, in code, and not left to the prompt: the model
    can name a program that does not exist, ignore the visa need, or cite a
    source that belongs to another program.
    """
    kept: list[Recommendation] = []
    rejected: list[RejectedRecommendation] = []
    seen: set[str] = set()

    for draft in answer.recommendations:
        problem = _find_problem(draft.program_id, draft.source_ids, seen, candidate, catalog)
        if problem:
            rejected.append(RejectedRecommendation(program_id=draft.program_id, reason=problem))
            continue
        seen.add(draft.program_id)
        # Rank follows the model's order, counted again after rejections (no gaps).
        kept.append(
            Recommendation(
                program_id=draft.program_id,
                rank=len(kept) + 1,
                rationale=draft.rationale,
                source_ids=draft.source_ids,
            )
        )

    reason = None
    if not kept:
        reason = answer.no_match_reason or "No recommendation passed validation."

    return RecommendationResult(recommendations=kept, rejected=rejected, reason=reason)


def _find_problem(
    program_id: str,
    source_ids: list[str],
    seen: set[str],
    candidate: CandidateProfile,
    catalog: Catalog,
) -> str | None:
    try:
        program = catalog.get_program(program_id)
    except UnknownProgramError:
        return f"unknown program id '{program_id}'"

    if program_id in seen:
        return f"program '{program_id}' is already recommended"

    if candidate.visa_need and candidate.visa_need.lower() not in (
        visa.lower() for visa in program.visa_types
    ):
        return f"program does not accept visa type '{candidate.visa_need}'"

    allowed = {program_id} | {pub.id for pub in catalog.publications_for(program_id)}
    invalid = [source for source in source_ids if source not in allowed]
    if invalid:
        return f"source ids not linked to this program: {', '.join(invalid)}"

    return None
