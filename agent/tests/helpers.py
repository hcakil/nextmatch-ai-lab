"""Small builders shared by the tests."""

from agent.models import Program, Publication


def make_program(id, specialty, research_areas, visa_types=("J-1",), **overrides) -> Program:
    data = {
        "id": id,
        "institution": f"Fictional {id} Hospital",
        "specialty": specialty,
        "visa_types": list(visa_types),
        "tier": 2,
        "city": "Testville",
        "state": "TS",
        "research_areas": research_areas,
    }
    return Program(**{**data, **overrides})


def make_publication(id, program_id) -> Publication:
    return Publication(
        id=id,
        title=f"Paper {id}",
        authors=["Tester A"],
        year=2022,
        abstract="An abstract.",
        program_id=program_id,
    )


def ids(programs: list[Program]) -> list[str]:
    return [program.id for program in programs]
