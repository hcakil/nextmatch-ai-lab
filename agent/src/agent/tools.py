from langchain_core.tools import BaseTool, StructuredTool

from agent.catalog import Catalog, UnknownProgramError
from agent.models import Program, Publication


def format_programs(programs: list[Program]) -> str:
    """Render search results as text that carries the program ids, so the model can cite them."""
    if not programs:
        return (
            "No matching programs found. The search matches words, not meaning. Try at most "
            "one or two other wordings (a synonym or the specialty name). If those also match "
            "nothing, stop searching and answer that no program fits."
        )
    blocks = []
    for program in programs:
        visas = ", ".join(program.visa_types) if program.visa_types else "none"
        blocks.append(
            f"Program id: {program.id}\n"
            f"Institution: {program.institution} ({program.city}, {program.state})\n"
            f"Specialty: {program.specialty}\n"
            f"Tier: {program.tier}\n"
            f"Accepted visa types: {visas}\n"
            f"Research areas: {program.research_areas}"
        )
    return "\n\n".join(blocks)


def format_publications(program_id: str, publications: list[Publication]) -> str:
    """Render a program's publications as text that carries the publication ids."""
    if not publications:
        return f"Program {program_id} has no linked publications."
    blocks = []
    for pub in publications:
        blocks.append(
            f"Publication id: {pub.id}\n"
            f"Title: {pub.title}\n"
            f"Authors: {', '.join(pub.authors)}\n"
            f"Year: {pub.year}\n"
            f"Abstract: {pub.abstract}"
        )
    return "\n\n".join(blocks)


def build_tools(catalog: Catalog) -> list[BaseTool]:
    """Create the two tools the agent can call, bound to one catalog."""

    def search_programs(
        query: str, specialty: str | None = None, visa: str | None = None
    ) -> str:
        """Search residency programs by keywords in their specialty and research areas.

        Use specialty (for example "Internal Medicine") and visa (for example "J-1")
        to restrict the results. Returns only programs that match the query words.
        """
        return format_programs(catalog.search(query, specialty=specialty, visa=visa))

    def get_program_publications(program_id: str) -> str:
        """Get the publications linked to one program, by its program id (for example "PRG-001")."""
        try:
            publications = catalog.publications_for(program_id)
        except UnknownProgramError:
            return f"Error: unknown program id '{program_id}'."
        return format_publications(program_id, publications)

    return [
        StructuredTool.from_function(search_programs),
        StructuredTool.from_function(get_program_publications),
    ]
