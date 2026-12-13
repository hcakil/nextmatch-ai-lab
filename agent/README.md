# agent

The Program Fit Agent: given a synthetic candidate profile, it searches a synthetic program catalog and returns a ranked list of programs, each with a rationale and the ids of the sources behind it. All data is synthetic.

The point of the agent is not only that it answers but that its answer can be checked: every recommendation names a program id and source ids, the rules (the program exists, the visa fits, the sources belong to the program) are enforced in code after the model answers, and the result lists every tool the model called.

## How it works

```
candidate profile -> assistant <-> tools (search_programs, get_program_publications)
                          |
                          v
                      finalize: the model gives a structured answer
                          |
                          v
                  validate_answer: rules checked in code
                          |
                          v
        ranked recommendations + rejected ones + the tool calls
```

- **Tools.** `search_programs` (keyword search over specialty and research areas, with optional specialty and visa filters) and `get_program_publications`. Both return text that carries the ids, so the model can cite them.
- **Search.** BM25 ranks the programs; a program is returned only if it shares a word with the query. Word forms match ("monitor" and "monitoring").
- **Validation.** After the model answers, a recommendation is dropped (and listed under `rejected`) when its program does not exist, the program does not accept the candidate's visa, a source id does not belong to the program, or the program was already recommended. Ranks are then numbered 1, 2, 3 without gaps.
- **Limit.** A run executes at most 6 tool calls (`MAX_TOOL_CALLS` in `graph.py`, the same number as the `max_tool_calls` of the eval cases). When the model asks for a call that would go past it, that call is not run and the run goes to the final answer, with a note that the search limit was reached. Calls that were not run do not appear in the result's tool calls. An empty search result also tells the model to try at most one or two other wordings and then answer that no program fits.
- **Errors.** An invalid candidate file, a broken catalog, or a missing API key stops the run before any model call (exit code 2). A final answer that does not fit the structure stops it with exit code 1 and no partial result.

## Quick start

This project has its own environment, separate from `learning/` and `evals/`:

```
cd agent
uv sync
uv run pytest
```

Tests never call a model; they use a scripted fake. A live run needs a Gemini key: copy `.env.example` to `.env` (git-ignored) and fill it in.

```
uv run python -m agent ../data/synthetic/candidates/cand-001.json
uv run python -m agent ../data/synthetic/candidates/cand-001.json --json   # full result as JSON
uv run python -m agent ../data/synthetic/candidates/cand-001.json --save ../data/synthetic/agent_runs/my-run   # also save the run (model, prompt version, code version, result) for `evals agent`
```

A candidate file has `target_specialty`, `research_summary`, `visa_need` (a visa type such as `"J-1"`, or `null` for none) and an optional `preferred_state`. The data lives in `data/synthetic/`: `programs.jsonl` (16 fictional programs), `program_publications.jsonl` (22 fictional papers) and `candidates/`.

## Example output

A live run on `cand-001.json` (internal medicine, heart failure research, needs J-1):

```
1. PRG-001
   Why: The candidate has two years of clinical research experience specifically in heart
   failure outcomes and remote patient monitoring, which directly matches Northvale Medical
   Center's stated research areas and their published trials ... the program accepts J-1 visas.
   Sources: PRG-001, SYN-1001, SYN-1002

Tool calls:
- search_programs({"visa": "J-1", "specialty": "Internal Medicine", "query": "heart failure"})
- get_program_publications({"program_id": "PRG-001"})
```

For `cand-005.json` (internal medicine, needs an O-1 visa that no program accepts) it returns an empty list and explains that the best research match only accepts J-1 and H-1B.

For `cand-003.json` (dermatology, which the catalog has no program for) the agent returns an empty list with the reason "No residency programs in the Dermatology specialty were found in the catalog", after two or three searches (it was up to 17 before the search limit, see Results).

## Results

Scored by `evals/` (`python -m evals agent`) against the answer key in `data/synthetic/agent_cases.jsonl`: ten synthetic candidates (normal matches, a visa trap, a near-miss research match, a specialty with no program, a synonym case). Model `gemini-2.5-flash`, prompt version `5d2c1a66`, three live runs before the search limit (`data/synthetic/agent_runs/baseline`, `repeat-1`, `repeat-2`) and three after it (`limit-1`, `limit-2`, `limit-3`), all on 2026-12-13. Counts are candidates that passed, out of ten. The prompt version is the same for both sets: it hashes the prompt and the tool descriptions, not the graph or the text a tool returns, so the folder name is what tells them apart. Runs saved from now on also carry a `code_version` (a hash of the parsed code of the graph, tools, catalog search, validation, prompt module and answer models; comments and whitespace do not change it), which would have told these two sets apart; these runs predate it and have none.

| Check | baseline | repeat-1 | repeat-2 | limit-1 | limit-2 | limit-3 |
|---|---|---|---|---|---|---|
| `expected_program` (first choice is acceptable) | 10 | 10 | 10 | 10 | 10 | 10 |
| `forbidden_programs` | 10 | 10 | 10 | 10 | 10 | 10 |
| `clean_output` (nothing rejected by validation) | 10 | 10 | 10 | 10 | 10 | 10 |
| `search_first` | 10 | 10 | 10 | 10 | 10 | 10 |
| `tool_budget` (at most 6 tool calls) | 8 | 8 | 8 | 10 | 10 | 10 |

Tool calls for the two candidates without a program:

| Candidate | baseline | repeat-1 | repeat-2 | limit-1 | limit-2 | limit-3 |
|---|---|---|---|---|---|---|
| `cand-003` (dermatology) | 17 | 8 | 8 | 3 | 2 | 2 |
| `cand-010` (radiology) | 7 | 8 | 7 | 3 | 4 | 3 |

What the numbers say, and do not say:

- The first choice and the visa and near-miss traps were right in all 60 runs, and no candidate's first choice differed between the two sets. Before the search limit the failures were always the same two candidates: the specialties with no program searched 17, 8 and 8 times (dermatology) and 7, 8 and 7 times (radiology) against a budget of 6. The answer was right ("no program"); the agent did not know when to stop searching. After the limit and the new empty-search message, no run used more than 6 calls and the two candidates used 2 to 4.
- The effect of the code limit and of the message was not separated. The most any of the 30 new runs used was 6 (one run, `cand-004`), and a call that was dropped is not saved, so it is not known whether the limit fired there. The limit is covered by unit tests with a scripted model; in live runs the drop most likely comes from the message.
- Runs are not identical: for `cand-004`, `cand-007` and `cand-009` the list of recommendations changed between runs (a second program added or dropped), and before the limit the number of searches for dermatology went from 17 to 8. The first choice stayed the same.
- Only the first recommendation is scored. A rationale that overstates what a source says is not caught: reading the baseline, one rationale described a paper on inhaled-steroid adherence as a "school-based program", and one said a program that accepts J-1 "fits your lack of visa needs". Both are wrong or odd and both passed.
- Ten candidates and three runs per version (six in all) are a small sample; these are counts, not rates.

## Tracing (optional)

`--trace` sends a run to [Langfuse](https://langfuse.com) as a trace: every model call and tool call, with timings and token counts. It is off by default; without the flag nothing is sent and Langfuse is not even imported. Tests and CI never trace.

```
uv run python -m agent ../data/synthetic/candidates/cand-003.json --trace
```

It needs `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` in `agent/.env` (`LANGFUSE_BASE_URL` is optional; the default is the EU cloud). Without them the command stops before any model call and names the missing variable. Each trace is tagged `candidate:<id>` and `prompt:<version>`, the same values a saved run holds, so a trace and a saved run can be matched. **Only synthetic data may be traced**: a trace leaves the machine.

What one real trace showed (`cand-003`, dermatology, `gemini-2.5-flash`, prompt `5d2c1a66`), compared with the saved result of the same run:

- **The result lists 5 tool calls; the trace shows 7 model calls.** Six are the loop (the sixth is the one that stops searching) and one is the final structured answer. The tool-call list does not show the model calls, so it cannot be used to count model cost.
- **Time is all model time.** The run took 3.6 s; each search took about 0.0 s because it is local, and each model call took 0.4 to 0.6 s. Wandering is expensive in model calls and tokens, not in search time.
- **Input tokens grow every round**, 521, 591, 650, 709, 768, then 1300, because the whole history is sent again each time; the jump at the sixth call follows the fifth search, whose result was probably long (not verified). Totals: 5772 input and 177 output tokens. The trace data I read had no price, only token counts.
- **The same candidate searched 5 times here and 17, 8 and 8 times in the three scored runs.** One trace is an example, not a measurement.
- **What a trace does not show:** whether a rationale is supported by its sources. Claim-level checking is still open.

## Known limits

- **Keyword search only.** Word forms match ("monitor" and "monitoring", "program" and "programs") through a small suffix-stripping step. Synonyms do not: "cardiac" does not find a program that only says "heart". Forms the rules do not cover ("randomize" and "randomized") stay different. The prompt asks the model to try several wordings and an empty search tells it to try at most one or two other wordings; that helps but is not guaranteed. On `cand-004.json` (cardiac rehabilitation and arrhythmia, where the catalog says "heart failure") the model searched "cardiac" and "cardiology", got nothing, and fell back to a broad search by specialty and visa; it never tried "heart". That works with 16 programs; it would not with a large catalog.
- **The model may skip a tool.** Validation checks that recommended programs and sources exist in the catalog, but it cannot tell whether the model searched first or answered from its own knowledge. The tool trace in the result shows what was called. In all six scored runs it always searched first.
- **Rationale text is not claim-checked.** A rationale can cite a real source id and still say something the source does not support. Only ids are validated. Seen live: for `cand-004.json` the first version said the program "directly aligns" with arrhythmia research, which the program's text never mentions. A prompt rule (claim only the overlap the tool results show; call the rest partial or adjacent) removed that wording in three of three runs, but wording is not verified by code; the eval harness needs a claim-level check.
- **Wandering on a no-match (reduced, not removed).** Before the search limit a specialty with no program made the model keep searching, often with unrelated words ('pathology', 'orthopedic'), before it answered 'none': dermatology 17, 8 and 8 searches, radiology 7, 8 and 7, against a budget of 6. After a hard limit of 6 tool calls in the graph and a clearer empty-search message: 3, 2 and 2, and 3, 4 and 3 (30 runs, `tool_budget` 10 of 10 in all three). The model still does not decide for itself when to stop; the limit is a fixed number, and a candidate that really needs more than 6 calls would be cut off. Which of the two changes did the work was not separated (see Results).
- **Synthetic data only.** A small fictional catalog (16 programs, 22 publications), so results show how the agent behaves, not how good real recommendations would be.
- **Small sample.** Ten candidates and three runs per version say little about quality on real data; see the results below.
- **Claim-level correctness is not scored.** The harness checks which program comes first, not whether each sentence of the rationale is supported by its sources.
