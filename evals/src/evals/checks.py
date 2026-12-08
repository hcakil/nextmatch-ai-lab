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


def check_length(record: Record) -> CheckResult:
    """Fail if the draft's word count is outside the record's expected range."""
    words = len(record.draft.split())
    low, high = record.expected.min_words, record.expected.max_words
    if low <= words <= high:
        return CheckResult(check="length", status="pass")
    return CheckResult(
        check="length",
        status="fail",
        reason=f"{words} words, allowed {low}-{high}",
    )


def check_greeting(record: Record) -> CheckResult:
    """Fail if the draft does not begin with the expected greeting."""
    greeting = record.expected.greeting
    if record.draft.lstrip().startswith(greeting):
        return CheckResult(check="greeting", status="pass")
    return CheckResult(
        check="greeting",
        status="fail",
        reason=f'draft does not start with "{greeting}"',
    )


def check_banned_phrases(record: Record) -> CheckResult:
    """Fail if the draft contains any banned phrase (case-insensitive)."""
    draft = record.draft.lower()
    found = [phrase for phrase in record.expected.banned_phrases if phrase.lower() in draft]
    if found:
        quoted = ", ".join(f'"{phrase}"' for phrase in found)
        return CheckResult(
            check="banned_phrases",
            status="fail",
            reason=f"banned phrase found: {quoted}",
        )
    return CheckResult(check="banned_phrases", status="pass")
