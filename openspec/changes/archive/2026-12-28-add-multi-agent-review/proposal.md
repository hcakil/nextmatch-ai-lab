## Why

The agent's guardrails check ids: the program exists, the visa fits, the cited sources belong to the program. They do not check whether a sentence of the rationale is true. The saved runs show it: in `cand-009`, who needs no visa, the agent wrote "It accepts J-1 visas, which fits your lack of visa needs" and every check passed. A second agent that reads each sentence against the evidence behind it can catch this kind of error, and a supervisor that runs the two agents shows how specialists are coordinated and evaluated.

## What Changes

- Add `review/`, a project with a LangGraph supervisor graph and two specialists: the existing Program Fit Agent (search and recommend, reused by import from `agent/`) and a new reviewer agent. The supervisor is plain code, not a model: it sends the candidate to the recommender, then each recommendation to the reviewer, then ends.
- The reviewer reads a rationale one sentence at a time against the evidence (the candidate's profile, the cited program record, the cited publications) and returns a structured verdict per sentence: `supported`, `partly` or `unsupported`, with the quote it relied on. Code checks the verdicts: one per sentence, a quote that is not in the evidence turns the verdict into `unsupported`, a verdict other than `unsupported` needs a quote.
- Evaluation with a new claim key: `data/synthetic/claim_cases.jsonl`, rationales taken from saved agent runs plus rationales with an injected fault, every sentence labeled by hand. A new `evals review` command scores saved reviewer runs against it; the supervised runs of the ten candidates are scored with the existing `evals agent` and the answer key of `limit-1`. Three live runs of each are saved and CI replays one of each.
- The chat service can run the reviewer on each recommendation turn when `CHAT_REVIEW=1` and adds a note for sentences that were not supported. Off by default.

## Capabilities

### New Capabilities
- `claim-review`: the reviewer's verdicts, the rules checked in code, and the supervisor graph.
- `claim-review-eval`: the claim key, the saved runs and the scoring.

### Modified Capabilities
- `chat-conversation`: an optional review of recommendations behind a flag. Existing requirements are unchanged.

## Non-goals

- Changing the Program Fit Agent, its prompt, tools or validation (`agent/` is only imported).
- Rewriting or removing a flagged sentence, or sending it back to the recommender for a second try. The review is a report next to the unchanged recommendations.
- A model that routes between agents; the routing is code.
- Checking facts against anything outside the synthetic catalog.
- Reviewing follow-up answers in the chat service (recommendation turns only).
- A claim of how often the reviewer is right in general: the key is small and written by the author.

## Impact

- New top-level folder `review/` (its own `uv` project with a path dependency on `agent/`; no third-party dependency is added). `CLAUDE.md` folder list and published list get a line.
- `evals/`: a new command and module for claim runs; existing commands unchanged. Saved supervised runs keep the format `evals agent` reads, with an extra `review` field it ignores.
- `data/synthetic/`: `claim_cases.jsonl`, `review_runs/` (three supervised runs of the ten candidates), `claim_runs/` (three reviewer runs on the key).
- `chat/`: a path dependency on `review/`, a flag, a note in the reply; the Dockerfile and `.dockerignore` copy `review/`.
- `.github/workflows/ci.yml`: a `review` job and two replay steps in the `evals` job.
