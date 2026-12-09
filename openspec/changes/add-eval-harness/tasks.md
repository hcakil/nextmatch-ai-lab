## 1. Project setup

- [x] 1.1 Create the `evals/` package skeleton and a test directory; confirm `pytest` runs from `evals/`
- [x] 1.2 Decide where dependencies live (reuse `learning/` environment or a new `evals/pyproject.toml`) and document it in `evals/README.md`

## 2. Record format

- [x] 2.1 Write the pydantic models for candidate, faculty, publication, draft, expected properties, and record
- [x] 2.2 Write the JSONL loader with line-numbered, field-named errors and duplicate-id detection
- [x] 2.3 Write tests for a valid record, a missing field, a wrong type, and a duplicate id

## 3. Checks

- [x] 3.1 Define the check result model (name, status, reason)
- [x] 3.2 Implement citation extraction (author-year patterns and identifier) with tests per pattern
- [x] 3.3 Implement the grounding check and test it with matching, fabricated, and no-citation drafts (fixtures built in pytest)
- [x] 3.4 Implement the length check and its tests (within range, too short, too long)
- [x] 3.5 Implement the greeting and banned-phrase checks and their tests

## 4. Runner

- [x] 4.1 Implement the runner that loads a dataset and runs all checks per record
- [x] 4.2 Implement the terminal report (one line per record plus summary)
- [x] 4.3 Implement the JSON results file with a configurable output path
- [ ] 4.4 Implement the exit-code policy (1 on grounding failure, 0 otherwise, distinct code for usage errors) and test all three cases

## 5. Synthetic data

- [ ] 5.1 Write 5 fictional records in `data/synthetic/` (candidate, faculty, publication abstracts, draft, expected properties)
- [ ] 5.2 Run the harness on the dataset and confirm it exits 0 with all records passing

## 6. Wrap-up

- [ ] 6.1 Write `evals/README.md`: what is measured, how to run, known limits (citation-only grounding)
- [ ] 6.2 Add a CI workflow that runs pytest and the harness on the synthetic dataset
