import pytest

from agent.catalog import Catalog, UnknownProgramError, _stem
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


@pytest.fixture
def catalog() -> Catalog:
    programs = [
        make_program("PRG-A", "Internal Medicine", "heart failure and remote monitoring"),
        make_program("PRG-B", "Internal Medicine", "diabetes care and primary care quality",
                     visa_types=["H-1B"]),
        make_program("PRG-C", "Pediatrics", "pediatric asthma and school health programs"),
        make_program("PRG-D", "Neurology", "stroke recovery and epilepsy genetics",
                     visa_types=[]),
    ]
    publications = [
        make_publication("SYN-1", "PRG-A"),
        make_publication("SYN-2", "PRG-A"),
        make_publication("SYN-3", "PRG-C"),
    ]
    return Catalog(programs, publications)


def ids(programs: list[Program]) -> list[str]:
    return [program.id for program in programs]


def test_matching_program_is_ranked_first(catalog):
    assert ids(catalog.search("heart failure"))[0] == "PRG-A"


def test_better_match_ranks_above_weaker_match(catalog):
    result = catalog.search("diabetes primary care heart")
    assert ids(result)[:2] == ["PRG-B", "PRG-A"]


def test_query_with_only_unknown_words_returns_nothing(catalog):
    assert catalog.search("banana tennis") == []


def test_zero_score_programs_are_not_returned(catalog):
    assert ids(catalog.search("asthma")) == ["PRG-C"]


def test_specialty_filter_is_case_insensitive(catalog):
    result = catalog.search("care monitoring", specialty="internal medicine")
    assert set(ids(result)) == {"PRG-A", "PRG-B"}


def test_specialty_filter_excludes_other_specialties(catalog):
    assert catalog.search("asthma", specialty="Neurology") == []


def test_visa_filter_keeps_only_programs_that_accept_the_visa(catalog):
    result = catalog.search("care monitoring", visa="H-1B")
    assert ids(result) == ["PRG-B"]


def test_program_without_visa_support_is_excluded_by_any_visa_filter(catalog):
    assert catalog.search("stroke epilepsy", visa="J-1") == []


def test_filter_to_a_single_program_still_finds_it(catalog):
    # The index covers the whole catalog, so a narrow filter must not lose a match.
    assert ids(catalog.search("stroke", specialty="Neurology")) == ["PRG-D"]


def test_publications_for_program_with_publications(catalog):
    assert [pub.id for pub in catalog.publications_for("PRG-A")] == ["SYN-1", "SYN-2"]


def test_publications_for_program_without_publications_is_empty(catalog):
    assert catalog.publications_for("PRG-B") == []


def test_publications_for_unknown_program_raises(catalog):
    with pytest.raises(UnknownProgramError):
        catalog.publications_for("PRG-999")


def test_word_found_in_half_of_the_programs_still_matches():
    # BM25 gives a word found in exactly half of the documents a weight of zero;
    # such a word must still count as a match.
    programs = [
        make_program("PRG-A", "Internal Medicine", "stroke recovery"),
        make_program("PRG-B", "Neurology", "epilepsy genetics"),
    ]
    catalog = Catalog(programs, [])
    assert ids(catalog.search("stroke")) == ["PRG-A"]


@pytest.mark.parametrize(
    "query, text",
    [
        ("monitor", "remote monitoring"),
        ("monitoring", "remote monitor"),
        ("program", "school health programs"),
        ("outcome", "surgical outcomes"),
        ("study", "ongoing studies"),
        ("screen", "screening and prevention"),
    ],
)
def test_word_forms_match(query, text):
    catalog = Catalog([make_program("PRG-A", "Internal Medicine", text)], [])
    assert ids(catalog.search(query)) == ["PRG-A"]


@pytest.mark.parametrize(
    "query, text",
    [
        ("stres", "stress and burnout"),  # "ss" endings are not treated as plurals
        ("hear", "heart failure"),  # a shorter word is not a form of a longer one
        ("cardiac", "heart failure"),  # synonyms are out of scope
        ("car", "caring for patients"),  # an ending is only stripped if 4+ letters remain
    ],
)
def test_words_that_must_not_match(query, text):
    catalog = Catalog([make_program("PRG-A", "Internal Medicine", text)], [])
    assert catalog.search(query) == []


def test_short_words_are_left_alone():
    assert [_stem(w) for w in ["gas", "is", "us", "bus", "sing"]] == ["gas", "is", "us", "bus", "sing"]
