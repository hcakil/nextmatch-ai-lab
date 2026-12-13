import pytest

from agent.catalog import Catalog
from agent.models import Program, Publication
from agent.tools import build_tools


@pytest.fixture
def tools() -> dict:
    programs = [
        Program(
            id="PRG-A",
            institution="Fictional A Hospital",
            specialty="Internal Medicine",
            visa_types=["J-1", "H-1B"],
            tier=1,
            city="Northvale",
            state="NV",
            research_areas="heart failure and remote monitoring",
        ),
        Program(
            id="PRG-B",
            institution="Fictional B Hospital",
            specialty="Pediatrics",
            visa_types=[],
            tier=3,
            city="Lakeshire",
            state="MN",
            research_areas="pediatric asthma",
        ),
    ]
    publications = [
        Publication(
            id="SYN-1",
            title="Remote monitoring trial",
            authors=["Lindqvist H", "Okoye N"],
            year=2022,
            abstract="A randomized trial.",
            program_id="PRG-A",
        )
    ]
    return {tool.name: tool for tool in build_tools(Catalog(programs, publications))}


def test_two_tools_with_clear_names(tools):
    assert set(tools) == {"search_programs", "get_program_publications"}


def test_search_text_carries_program_id_and_fields(tools):
    text = tools["search_programs"].invoke({"query": "heart failure"})
    assert "Program id: PRG-A" in text
    assert "Fictional A Hospital (Northvale, NV)" in text
    assert "Accepted visa types: J-1, H-1B" in text


def test_search_with_no_match_says_so(tools):
    text = tools["search_programs"].invoke({"query": "banana"})
    assert text.startswith("No matching programs found.")


def test_empty_search_tells_the_model_how_to_continue_and_when_to_stop(tools):
    text = tools["search_programs"].invoke({"query": "banana"})
    assert "at most one or two other wordings" in text
    assert "a synonym or the specialty name" in text
    assert "stop searching and answer that no program fits" in text


def test_search_shows_no_visa_programs_explicitly(tools):
    text = tools["search_programs"].invoke({"query": "asthma"})
    assert "Accepted visa types: none" in text


def test_search_accepts_filters(tools):
    text = tools["search_programs"].invoke(
        {"query": "heart asthma", "specialty": "Pediatrics"}
    )
    assert "PRG-B" in text
    assert "PRG-A" not in text


def test_publications_text_carries_publication_id(tools):
    text = tools["get_program_publications"].invoke({"program_id": "PRG-A"})
    assert "Publication id: SYN-1" in text
    assert "Lindqvist H, Okoye N" in text
    assert "Year: 2022" in text


def test_program_without_publications_is_stated(tools):
    text = tools["get_program_publications"].invoke({"program_id": "PRG-B"})
    assert text == "Program PRG-B has no linked publications."


def test_unknown_program_id_is_an_explicit_error_text(tools):
    text = tools["get_program_publications"].invoke({"program_id": "PRG-999"})
    assert text == "Error: unknown program id 'PRG-999'."


def test_tool_arguments_have_real_names(tools):
    # Plain Tool wrappers showed up as `__arg1` in the Unit 3 runs; named arguments read better.
    assert set(tools["search_programs"].args) == {"query", "specialty", "visa"}
    assert set(tools["get_program_publications"].args) == {"program_id"}
