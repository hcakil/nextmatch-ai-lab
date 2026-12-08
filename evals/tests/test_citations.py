from pathlib import Path

import pytest

from evals.citations import extract_citations
from evals.loader import load_records

DATASET = Path(__file__).resolve().parents[2] / "data" / "synthetic" / "records.jsonl"


@pytest.mark.parametrize(
    ("text", "surname", "year"),
    [
        ("I read Oyelaran et al., 2023, with interest.", "Oyelaran", 2023),
        ("See Oyelaran et al. (2023) for details.", "Oyelaran", 2023),
        ("The study by Brandt and Lindqvist, 2020, was useful.", "Brandt", 2020),
        ("In Whitfield (2020), readmissions fell.", "Whitfield", 2020),
        ("As Mbeki, 2022 showed, scales help.", "Mbeki", 2022),
        ("Haddad & Raman (2019) described it.", "Haddad", 2019),
    ],
)
def test_author_year_forms(text: str, surname: str, year: int) -> None:
    citations = extract_citations(text)

    assert len(citations) == 1
    assert citations[0].surname == surname
    assert citations[0].year == year


@pytest.mark.parametrize(
    ("text", "identifier"),
    [
        ("Your trial (SYN-0003) shows a drop.", "SYN-0003"),
        ("See PMID: 12345678 for the abstract.", "12345678"),
        ("See PMID 12345678 for the abstract.", "12345678"),
    ],
)
def test_identifier_forms(text: str, identifier: str) -> None:
    citations = extract_citations(text)

    assert [citation.identifier for citation in citations] == [identifier]


def test_year_alone_is_not_a_citation() -> None:
    assert extract_citations("In 2022 I joined a research group. Since 2020 we publish.") == []


def test_no_citations() -> None:
    assert extract_citations("Dear Dr. Papadakis, I am applying for residency.") == []


def test_order_and_repeats() -> None:
    text = "First Whitfield (2020), then SYN-0001, then Whitfield (2020) again."

    citations = extract_citations(text)

    assert [citation.text for citation in citations] == ["Whitfield (2020)", "SYN-0001"]


def test_dataset_drafts_yield_expected_citations() -> None:
    by_id = {record.id: record for record in load_records(DATASET)}

    def found(record_id: str) -> list[str]:
        return [citation.text for citation in extract_citations(by_id[record_id].draft)]

    assert found("rec-001") == ["Brandt and Lindqvist, 2020"]  # "your 2022 trial ..." not supported
    assert found("rec-002") == ["SYN-0003", "SYN-0004"]
    assert found("rec-003") == ["Oyelaran et al., 2023", "Fischer and Oyelaran, 2021"]
    assert found("rec-004") == []
    assert found("rec-005") == ["Whitfield (2020)", "Mbeki (2022)"]
