from evals.citations import Citation, extract_citations
from evals.models import Publication, Record
from evals.results import CheckResult


def _first_author_surname(publication: Publication) -> str:
    # Authors are stored PubMed-style, "Lindqvist H": the surname comes first.
    return publication.authors[0].split()[0].lower()


def _is_grounded(citation: Citation, publications: list[Publication]) -> bool:
    if citation.identifier is not None:
        wanted = citation.identifier.lower()
        return any(publication.id.lower() == wanted for publication in publications)

    return any(
        _first_author_surname(publication) == (citation.surname or "").lower()
        and publication.year == citation.year
        for publication in publications
    )


def check_grounding(record: Record) -> CheckResult:
    """Fail if the draft cites a publication that is not in the record's publication list."""
    missing = [
        citation.text
        for citation in extract_citations(record.draft)
        if not _is_grounded(citation, record.publications)
    ]
    if missing:
        quoted = ", ".join(f'"{text}"' for text in missing)
        return CheckResult(
            check="grounding",
            status="fail",
            reason=f"cited publication not in record: {quoted}",
        )
    return CheckResult(check="grounding", status="pass")
