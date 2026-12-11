## Context

See proposal.md for motivation. The repo is a public portfolio; all data is synthetic and no production code is reused. `evals/` is empty. Python 3.12 with uv, pydantic and pytest are already available in `learning/`. v1 scores drafts that are stored in the records; it never calls an LLM.

## Goals / Non-Goals

**Goals:**
- Checks are small pure functions, easy to test and reuse later (for example as an online guardrail).
- A run is deterministic, fast, and needs no API key, so it can run on every CI build.
- Adding a new check later (for example an LLM-as-judge) does not require changing the record format or runner contract.

**Non-Goals:**
- Plugin system, config files, or a web UI.
- Natural-language claim verification. v1 grounds citations only.

## Decisions

**Pydantic models for records and results.** Validation errors carry field paths, which supports the "name the line and field" requirement. Alternative: dataclasses plus manual validation; rejected as more code for worse errors.

**Checks are pure functions `(record) -> CheckResult`.** No shared state, no I/O. Alternative: a class hierarchy with a registry; rejected as overbuilt for two checks.

**Citation matching by first-author surname plus year, or by identifier.** Drafts rarely quote titles exactly, and author-year is how people cite in outreach emails. Alternative: fuzzy title matching; rejected for v1 because it adds false matches and a threshold to tune. Known gap: a draft can misdescribe a real paper's findings and still pass. See Risks.

**Citation extraction by regular expressions.** Patterns for "Surname et al., YYYY", "Surname and Surname, YYYY", "Surname (YYYY)" and PMID-style identifiers. Alternative: ask an LLM to extract; rejected because it makes the check non-deterministic and paid.

**Zero tolerance only for grounding.** Grounding failures exit with 1. Length and tone are reported only until thresholds are tuned on real runs. Alternative: fail on everything; rejected because untuned thresholds would make CI noisy.

**Negative examples live in test fixtures, not in `data/synthetic/`.** The dataset represents drafts expected to pass; deliberately fabricated drafts are built inside pytest so that the committed dataset keeps the CI exit code at 0 while the checks are still proven to catch failures.

**Layout.** `evals/` holds the package (models, checks, runner) and its tests; the runner is started with a `python -m` entry point. Exact module names are left to implementation.

## Risks / Trade-offs

- [A draft cites a real paper but invents what it found] → Not detected in v1; documented as a known limit in the README, and LLM-as-judge or claim checks are a follow-up.
- [Regex misses an unusual citation format and lets a fake one through] → Unit tests cover each supported pattern; unsupported formats are listed in the README.
- [Word-range and phrase lists are guesses] → Reported only, not CI-failing, until tuned.
- [Synthetic data is too clean to be a strong test] → Start with 5 records, add harder cases (near-miss names, missing years) over time.

## Decisions (resolved after implementation)

**Free-form citation forms are not supported in v1.** A phrase such as "your 2022 trial with Okoye and Brandt" (in `rec-001`) carries a year but no first-author surname, so it cannot be matched to a publication by the rule used for author-year citations. Supporting it would need broader patterns and would raise the false-positive risk (for example "your 2020 visit"). It stays a documented known limit (see `evals/README.md`) and `tests/test_citations.py` pins the current behaviour. A cheap partial check (match the year against the record's publications) or claim-level checking with an LLM judge can be proposed as a separate change.
