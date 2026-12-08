import re

from pydantic import BaseModel

# "Oyelaran et al., 2023", "Brandt and Lindqvist, 2020", "Whitfield (2020)", "Whitfield, 2020".
# A bare "Name 2020" is not matched: it would turn "In 2022 we ..." into a citation.
_NAME = r"[A-Z][A-Za-z'’\-]+"
_YEAR = r"(?:19|20)\d{2}"
_AUTHOR_YEAR = re.compile(
    rf"(?P<surname>{_NAME})"
    rf"(?:"
    rf"(?:\s+et\s+al\.?|\s+(?:and|&)\s+{_NAME})(?:,\s*|\s*\(|\s+)"  # extra authors, then year
    rf"|,\s*"  # "Surname, 2020"
    rf"|\s*\("  # "Surname (2020)"
    rf")"
    rf"(?P<year>{_YEAR})\)?"
)

# Publication identifiers: synthetic ids ("SYN-0003") and PubMed ids ("PMID: 12345").
_IDENTIFIER = re.compile(r"\b(?P<synthetic>SYN-\d+)\b|\bPMID:?\s*(?P<pmid>\d+)\b")


class Citation(BaseModel):
    text: str
    surname: str | None = None
    year: int | None = None
    identifier: str | None = None


def extract_citations(draft: str) -> list[Citation]:
    """Return the citations found in a draft, in order of appearance, without repeats."""
    found: list[tuple[int, Citation]] = []

    for match in _AUTHOR_YEAR.finditer(draft):
        found.append(
            (
                match.start(),
                Citation(
                    text=match.group(0),
                    surname=match.group("surname"),
                    year=int(match.group("year")),
                ),
            )
        )

    for match in _IDENTIFIER.finditer(draft):
        identifier = match.group("synthetic") or match.group("pmid")
        found.append((match.start(), Citation(text=match.group(0), identifier=identifier)))

    citations: list[Citation] = []
    seen: set[str] = set()
    for _, citation in sorted(found, key=lambda item: item[0]):
        if citation.text not in seen:
            seen.add(citation.text)
            citations.append(citation)
    return citations
