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

## Scoring the Program Fit Agent

The same harness scores saved runs of the Program Fit Agent (`agent/`). It reads files only: no model is called and no key is needed.

```
cd evals
uv run python -m evals agent ../data/synthetic/agent_cases.jsonl ../data/synthetic/agent_runs/baseline --output agent-results.json
```

Two inputs:

- **Cases** (`data/synthetic/agent_cases.jsonl`, one line per candidate): the answer key. `id` is the candidate file name without the extension; `acceptable_programs` lists the programs that count as a correct first choice (an empty list means that no recommendation is correct); `forbidden_programs` must not appear at any rank; `max_tool_calls` is the search budget; `note` explains why the answer is what it is.
- **Saved runs** (a folder of JSON files written by `python -m agent <candidate> --save <folder>`): the candidate id, the model name, a prompt version (a hash of the instruction text, so it changes whenever the prompt or a tool description is edited), a code version (a hash of the code that shapes a run; runs saved before it existed do not have one; the loader ignores it) and the full result.

Five checks run on every saved run:

| Check | Fails when | Affects exit code |
|---|---|---|
| `expected_program` | the first recommendation is not an acceptable program (or, when none is acceptable, anything is recommended) | yes (exit 1) |
| `forbidden_programs` | any recommendation names a forbidden program | yes (exit 1) |
| `clean_output` | the agent's own validation rejected something the model proposed | no |
| `search_first` | the first tool call is not a program search | no |
| `tool_budget` | the run made more tool calls than the case allows | no |

A case without a saved run also fails the run (exit 1). Exit code 2 means the tool could not run: a missing file, an invalid field (the message names the file and the field), or a saved run for a candidate that has no case. The command above is separate from the draft-scoring command; both are unchanged by each other.

**What the CI step protects, and what it does not.** CI replays the committed `limit-1` run, the first one made after the search limit (so it reflects the current agent; `baseline` is the run from before it). That protects the scoring code, the case file and the saved run from edits that break them. It does not run the agent, so a prompt change that makes the live agent worse is not seen until someone runs the agent live, saves a new run and commits it. That is the price of keeping the API key and the cost out of CI. Each saved run records the model, a prompt version (a hash of the instruction text and the tool descriptions) and a code version (a hash of the parsed code of the graph, the tools, the catalog search, the validation, the prompt module and the answer models), so a recording made with different instructions or different code can be told apart. The 60 runs recorded before the code version existed have none. Results of repeated live runs are in `agent/README.md`.

## Scoring the chat service

`evals chat` scores saved conversations of the chat service (`chat/`) the same way: files only, no model, no key.

```
uv run python -m evals chat ../data/synthetic/chat_cases.jsonl ../data/synthetic/agent_cases.jsonl ../data/synthetic/chat_runs --output chat-results.json
```

Each conversation in `chat_cases.jsonl` names an `answer_key` (a case of `agent_cases.jsonl`, whose acceptable and forbidden programs apply to it) and, per turn, the user message and the status the service should return (`needs_info` with the missing field, `recommendations`, or `answer`). The transcripts are the JSON files written by `python -m chat.run_cases`.

| Check | Passes when | Fails the build |
|---|---|---|
| `asks_for_missing` | on a turn that should ask, the service asks for exactly that field and recommends nothing | yes |
| `expected_program` | the first choice of the last turn that recommended something is acceptable (or nothing is recommended when the key accepts none) | yes |
| `forbidden_programs` | no turn recommends a forbidden program | yes |
| `turn_statuses` | every turn has the status the case expects | no |
| `follow_up_replies` | a follow-up reply is neither empty nor the fixed "could not be checked" reply | no |

A conversation with no transcript fails the build (exit code 1). A transcript with the wrong number of turns, a transcript with no case or an unknown answer key is a usage error (exit code 2). CI replays the committed run in `data/synthetic/chat_runs`.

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
- A claim-level check for the agent: does a rationale say only what its sources say (probably an LLM judge).
- A larger synthetic dataset with harder cases (near-miss names, missing years).

The specs for this harness live in `openspec/specs/` (`eval-records`, `eval-checks`, `eval-runner`); the change history is in `openspec/changes/archive/`.
