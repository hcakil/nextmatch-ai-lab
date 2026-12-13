## 1. Cases and saved runs

- [x] 1.1 Write the pydantic models for a case and a saved run in `evals/` (the saved run reads only the fields it needs and ignores unknown ones)
- [x] 1.2 Write the cases loader (line-numbered, field-named errors, duplicate ids, overlapping lists) and the saved-run loader (file- and field-named errors, folder loading)
- [x] 1.3 Tests: valid case, no-match case, overlapping lists, missing field, duplicate id, valid saved run, missing field in a saved run, unknown field ignored

## 2. Checks

- [x] 2.1 Reuse the existing check result model; implement the expected-first-choice and forbidden-program checks
- [x] 2.2 Tests for both: acceptable and wrong first choice, nothing recommended, recommendation when none expected, forbidden at a lower rank (fabricated runs built in pytest, not in the dataset)
- [x] 2.3 Implement the clean-output, search-first and tool-call-budget checks and their tests

## 3. Runner

- [x] 3.1 Implement the runner: load cases and runs, pair them, run every check, report a case without a run as a failure, report a run without a case as an error
- [x] 3.2 Implement the terminal report (one line per case, summary with model, prompt version and per-check counts) and the JSON results file
- [x] 3.3 Wire `python -m evals agent <cases> <runs-dir> [--output]` and keep the existing command unchanged; implement the exit-code policy (1, 2, 0)
- [x] 3.4 Tests for the report, the JSON file, all exit codes and for the old command still working

## 4. Saving runs in the agent

- [x] 4.1 Implement the prompt version (hash of the instruction text and the tool descriptions) and the model name lookup in `agent/`
- [x] 4.2 Add `--save <dir>` to `python -m agent` (one file per candidate, not written for a failed run) and tests with the scripted model, including that editing the prompt changes the version

## 5. Candidates, cases and a baseline run

- [x] 5.1 Grow `data/synthetic/candidates/` to about ten candidates (common cases, visa traps, a specialty with no program, near-miss research matches, a synonym case)
- [x] 5.2 Write `data/synthetic/agent_cases.jsonl` with acceptable and forbidden programs and a note per case; check each case against the catalog by reading it once
- [x] 5.3 Run the agent live on every candidate, save the runs as the `baseline` folder, read them before committing, and score them (a failing case is a finding: decide whether the case or the agent is wrong)
- [x] 5.4 Add a test in `agent/` that every candidate file has a case and the other way round (the two projects share the data folder)

## 6. CI and documentation

- [ ] 6.1 Add the replay step to the `evals` job in `.github/workflows/ci.yml` and confirm it passes locally with the same commands
- [ ] 6.2 Update `evals/README.md`: the agent command, the case and saved-run formats, the five checks, the exit codes, and what the CI replay does and does not protect
- [ ] 6.3 Run the live agent two more times on every candidate (separate folders), score the three runs, and build the results table (model, prompt version, counts per check) for the `agent/` or repo README; note the spread
- [ ] 6.4 Record the findings in `docs/PROGRESS.md`: what the scoring showed, which fixes it suggests, and what the claim-level change should start from
