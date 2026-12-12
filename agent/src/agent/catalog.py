import re

from rank_bm25 import BM25Okapi

from agent.models import Program, Publication


class UnknownProgramError(KeyError):
    """Raised when a program id is not in the catalog."""


def _stem(word: str) -> str:
    """Strip a common English ending so that word forms match ("monitoring" -> "monitor").

    Deliberately small: no dictionary and no synonyms. The same rule is applied to
    the query and to the program text, so the stems only need to be consistent,
    not real words. An "ing" or "ed" ending is only stripped when at least four
    letters remain, so "caring" does not become "car". Known limit: forms the
    rules do not cover ("randomize" and "randomized") stay different.
    """
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 6 and word.endswith("ing"):
        return word[:-3]
    if len(word) > 5 and word.endswith("ed"):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _tokens(text: str) -> list[str]:
    return [_stem(word) for word in re.findall(r"\w+", text.lower())]


class Catalog:
    """Programs and their publications, with keyword search over the programs.

    A program matches when it shares at least one word with the query; BM25
    only decides the order. Matching is not left to the BM25 score because a
    word found in exactly half of the documents gets a weight of zero, which
    would drop a real match. The index is built once over the whole catalog:
    building it over a filtered subset would skew the weights. Filters are
    applied to the ranked results instead.
    """

    def __init__(self, programs: list[Program], publications: list[Publication]):
        self.programs = programs
        self.publications = publications
        self._by_id = {program.id: program for program in programs}
        documents = [_tokens(f"{program.specialty} {program.research_areas}") for program in programs]
        self._term_sets = [set(document) for document in documents]
        self._index = BM25Okapi(documents)

    def get_program(self, program_id: str) -> Program:
        try:
            return self._by_id[program_id]
        except KeyError:
            raise UnknownProgramError(program_id) from None

    def search(
        self, query: str, specialty: str | None = None, visa: str | None = None
    ) -> list[Program]:
        """Return programs that match at least one query term, best match first.

        Programs that share no word with the query are never returned, so an
        unrelated query gives an empty list rather than a list of unrelated
        programs. Ties keep catalog order.
        """
        query_terms = _tokens(query)
        scores = self._index.get_scores(query_terms)
        ranked = sorted(
            zip(scores, self._term_sets, self.programs),
            key=lambda item: item[0],
            reverse=True,
        )

        results = []
        for _score, terms, program in ranked:
            if terms.isdisjoint(query_terms):
                continue
            if specialty and program.specialty.lower() != specialty.lower():
                continue
            if visa and visa.lower() not in (v.lower() for v in program.visa_types):
                continue
            results.append(program)
        return results

    def publications_for(self, program_id: str) -> list[Publication]:
        """Return the publications linked to a program; unknown ids raise, not return []."""
        self.get_program(program_id)
        return [pub for pub in self.publications if pub.program_id == program_id]
