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

For `cand-003.json` (dermatology, which the catalog has no program for) the agent returns an empty list with the reason "No residency programs in the Dermatology specialty were found in the catalog", after several searches.

## Known limits

- **Keyword search only.** Word forms match ("monitor" and "monitoring", "program" and "programs") through a small suffix-stripping step. Synonyms do not: "cardiac" does not find a program that only says "heart". Forms the rules do not cover ("randomize" and "randomized") stay different. The prompt asks the model to try several wordings and an empty search tells the model to try synonyms or a broader query; that helps but is not guaranteed. On `cand-004.json` (cardiac rehabilitation and arrhythmia, where the catalog says "heart failure") the model searched "cardiac" and "cardiology", got nothing, and fell back to a broad search by specialty and visa; it never tried "heart". That works with 16 programs; it would not with a large catalog.
- **The model may skip a tool.** Validation checks that recommended programs and sources exist in the catalog, but it cannot tell whether the model searched first or answered from its own knowledge. The tool trace in the result shows what was called. In three live runs it always searched first.
- **Rationale text is not claim-checked.** A rationale can cite a real source id and still say something the source does not support. Only ids are validated. Seen live: for `cand-004.json` the first version said the program "directly aligns" with arrhythmia research, which the program's text never mentions. A prompt rule (claim only the overlap the tool results show; call the rest partial or adjacent) removed that wording in three of three runs, but wording is not verified by code; the eval harness needs a claim-level check.
- **Wandering on a no-match.** For a specialty with no program the model ran eleven searches, some of them unrelated ("medicina", "Surgery"), before giving up. The answer was right; the cost is higher than needed.
- **Synthetic data only.** A small fictional catalog (16 programs, 22 publications), so results show how the agent behaves, not how good real recommendations would be.
- **Not scored yet.** The eval harness in `evals/` does not read this output yet; scoring it is the next change.
