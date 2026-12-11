# evals

An offline eval harness that scores outreach email drafts with rule-based checks. It answers one question: *did this draft cite a paper that the faculty member's record does not contain?* All data is synthetic.

The use case: international medical graduates write outreach emails to program faculty. A draft that praises a paper the faculty member never wrote is the most damaging failure, and reading drafts by hand does not scale or catch regressions. This harness makes that check automatic and repeatable, so it can run on every change in CI.

## What it measures

| Check | Fails when | Affects exit code |
|---|---|---|
| `grounding` | the draft cites a publication that is not in the record's publication list | yes (exit 1) |
| `length` | the word count is outside the record's expected range | no |
| `greeting` | the draft does not start with the expected greeting | no |
| `banned_phrases` | the draft contains a banned phrase (case-insensitive) | no |

Grounding has zero tolerance: one fabricated citation fails the run. Length and tone are reported but do not fail the run yet, because their thresholds are still untuned guesses.

## Quick start

This project has its own environment, separate from `learning/`:

```
cd evals
uv sync
uv run pytest
uv run python -m evals ../data/synthetic/records.jsonl --output results.json
```

`--output` is optional and writes per-record results and totals as JSON.

## Example output

A clean run over the five synthetic records:

```
rec-001  grounding:pass  length:pass  greeting:pass  banned_phrases:pass
rec-002  grounding:pass  length:pass  greeting:pass  banned_phrases:pass
rec-003  grounding:pass  length:pass  greeting:pass  banned_phrases:pass
rec-004  grounding:pass  length:pass  greeting:pass  banned_phrases:pass
rec-005  grounding:pass  length:pass  greeting:pass  banned_phrases:pass
5 of 5 records fully passing; grounding failures: 0
```

A draft that cites a paper that is not in its record:

```
rec-003-fabricated  grounding:FAIL (cited publication not in record: "Okafor et al., 2019")  length:pass  greeting:pass  banned_phrases:pass
0 of 1 records fully passing; grounding failures: 1
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | no grounding failure (length and tone failures may still be reported) |
| 1 | at least one grounding failure |
| 2 | usage error: file not found, invalid JSON, or an invalid record (the message names the file, line and field) |

Usage errors use a separate code so that "the draft quality dropped" and "the tool could not run" look different in CI.

## Record format

Datasets are JSONL files, one record per line, stored under `data/synthetic/`. A record looks like this (shortened):

```json
{
  "id": "rec-001",
  "candidate": {"name": "...", "medical_school": "...", "graduation_year": 2021, "target_specialty": "...", "summary": "..."},
  "faculty": {"name": "...", "title": "Dr.", "institution": "...", "department": "..."},
  "publications": [
    {"id": "SYN-0001", "title": "...", "authors": ["Lindqvist H", "Okoye N"], "year": 2022, "abstract": "..."}
  ],
  "draft": "Dear Dr. Lindqvist,\n\n...",
  "expected": {"min_words": 120, "max_words": 250, "greeting": "Dear Dr. Lindqvist,", "banned_phrases": ["biggest fan"]}
}
```

The publication list stands in for the papers that a real pipeline would retrieve from PubMed before drafting. The harness does not call PubMed or any LLM; it only checks the draft against the list in the record. Publication ids carry a `SYN-` prefix to make clear that they are fictional.

## How it works

```
records.jsonl -> loader -> checks -> report -> exit code
                  (pydantic)  (pure functions)  (terminal + JSON)
```

- `models.py`, `loader.py`: pydantic models and a JSONL loader that reports file, line and field on bad input and rejects duplicate ids.
- `citations.py`: extracts citations from a draft: `Surname et al., 2023`, `Surname and Surname, 2020`, `Surname (2020)`, `Surname, 2020`, `SYN-0003` and `PMID: 12345`.
- `checks.py`: each check is a pure function `record -> CheckResult`. A citation matches a publication by identifier, or by first-author surname and year.
- `runner.py`, `report.py`, `cli.py`: run all checks on all records, print one line per record plus a summary, optionally write JSON, and return the exit code.

Fabricated-citation cases are built inside the tests, not in the dataset, so the committed dataset stays clean and CI stays green while the checks are still proven to catch failures.

## Known limits

- Grounding checks **citations only**. A draft that cites a real paper but misstates its findings still passes.
- Citation forms outside the supported list are not extracted. For example, "your 2022 trial with Okoye and Brandt" (in `rec-001`) is not detected as a citation.
- A capitalised word followed by a comma and a year ("University, 2019") can be read as a citation and cause a false failure.
- Only the first author is matched, so "Lindqvist (2020)" does not match a paper whose first author is Brandt.
- The dataset has five synthetic records. It shows the format and proves the checks, but it is far too small to measure model quality.
- Length and tone thresholds are guesses and are not tuned.

## Next steps

- Personalization scoring with an LLM judge.
- Cost and latency measurement once the harness generates drafts itself.
- Scoring output from the Program Fit Agent (`agent/`) with the same grounding idea.
- A larger synthetic dataset with harder cases (near-miss names, missing years).

The specs for this harness live in `openspec/specs/` (`eval-records`, `eval-checks`, `eval-runner`); the change history is in `openspec/changes/archive/`.
