"""Reply text built in code from the agent's validated result.

The model's free text never reaches the user on a recommendation turn: only what passed the
agent's validation is shown, in a fixed layout.
"""

from agent.catalog import Catalog
from agent.models import RecommendationResult


def recommendation_reply(result: RecommendationResult, catalog: Catalog) -> str:
    if not result.recommendations:
        return f"No program fits. {result.reason}"
    lines = ["Recommended programs:"]
    for item in result.recommendations:
        program = catalog.get_program(item.program_id)
        sources = ", ".join(item.source_ids)
        lines.append(
            f"{item.rank}. {program.id} - {program.institution} ({program.city}, {program.state}): "
            f"{item.rationale} [Sources: {sources}]"
        )
    return "\n".join(lines)
