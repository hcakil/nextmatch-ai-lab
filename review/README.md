# review

A second agent that checks the reasons the Program Fit Agent gives, and a supervisor graph that runs the two.

The agent's code checks ids: the program exists, the visa fits, the cited sources belong to the program. It does not check whether a *sentence* of a rationale is true. The saved runs show the gap: for a candidate who needs no visa, the agent wrote "It accepts J-1 visas, which fits your lack of visa needs", and every check passed. The reviewer reads each sentence against the evidence behind it.

## How it works

```
candidate ──> supervisor ──> recommender (the Program Fit Agent, imported from agent/)
                  │                │ result: recommendations with rationales and source ids
                  │<───────────────┘
                  └──> reviewer, once per recommendation ──> a verdict per sentence ──> supervisor ──> end
```

- **The supervisor is code, not a model.** A LangGraph graph with three nodes. `next_worker` looks at the state: no result yet → recommender; a result with recommendations and no review → reviewer; otherwise end. There are two fixed steps, so a model that chose between them would add cost and a way to fail. When the agent finds no program, the reviewer is not called. The recommendations in the supervised result are exactly the agent's; the review is a report next to them, nothing is rewritten or dropped.
- **The reviewer takes one rationale.** Code splits it into numbered sentences. The evidence is the candidate's profile, the record of the recommended program (specialty, visa types, tier, state, research areas) and the title and abstract of each *cited* publication. The model returns, for each number, `supported`, `partly` or `unsupported`, a quote and a reason.
- **Rules in code** (`reviewer.check_draft`): exactly one verdict per sentence number, otherwise the review is invalid; a `supported` or `partly` verdict needs a quote; a quote that is not in the evidence (lowercase, spaces collapsed) turns the verdict into `unsupported`, and what the model said is kept in `model_verdict`. A recommendation is flagged when any sentence is not `supported`.
- A true fact offered as a reason that does not apply is `partly`: "accepts J-1" is true, "which fits your lack of visa needs" does not follow. The prompt says this in general terms. It was written after that sentence had been found in the saved agent runs, so the prompt is not independent of that example.

## Run it

```
cd review && uv sync && uv run pytest                    # 30 tests, scripted model: no key, no network
uv run python -m review run ../data/synthetic/candidates --save ../data/synthetic/review_runs/my-run
uv run python -m review claims ../data/synthetic/claim_cases.jsonl --save ../data/synthetic/claim_runs/my-run
cd ../evals
uv run python -m evals agent ../data/synthetic/agent_cases.jsonl ../data/synthetic/review_runs/my-run
uv run python -m evals review ../data/synthetic/claim_cases.jsonl ../data/synthetic/claim_runs/my-run
```

`run` and `claims` need a Gemini key (`agent/.env` or `GEMINI_API_KEY`); the two `evals` commands never call a model. A supervised run is saved in the agent's format plus a `review` field, so `evals agent` scores it with the same answer key as any agent run.

The chat service can use the reviewer: with `CHAT_REVIEW=1` each recommendation turn is reviewed and the reply gets a line per sentence that is not supported (the agent's own sentence and a verdict, never the reviewer's free text; that stays in the `review` field of the response). If the review fails, the turn still returns its recommendations. It is off by default.

## The claim key

`data/synthetic/claim_cases.jsonl` holds 23 rationales and a label for each of their 50 sentences, written by the author: 36 `supported`, 9 `partly`, 5 `unsupported`.

- 15 rationales come from saved agent runs (`origin: saved-run:<run>/<candidate>`), among them four versions of the `cand-009` visa sentence, which are marked `must_flag`.
- 8 are constructed: a true sentence next to a sentence with one injected fault (a wrong number, a visa the program does not take, a wrong state, "caused" where the abstract says "associated", a tier claim, a claim that does not match the candidate's work), and one with correct arithmetic as a control.
- Borderline labels have a note. They are the least certain; a different author would label some differently.

## Results

Gemini 2.5 Flash, 2026-12-28. Three live runs of the reviewer over the key (`data/synthetic/claim_runs/`), scored by `python -m evals review`:

| | run 1 | run 2 | run 3 |
|---|---|---|---|
| Sentences labeled `partly` or `unsupported` that were flagged | 12 of 14 | 12 of 14 | 12 of 14 |
| Sentences labeled `supported` that were flagged (false alarms) | 8 of 36 | 7 of 36 | 8 of 36 |
| Same label as the key | 39 of 50 | 40 of 50 | 40 of 50 |

- **The `cand-009` visa sentence was flagged in all four versions, in all three runs** (the one check that fails CI). All seven injected faults were caught in every run. The two sentences missed in each run are the same two borderline labels (the `publications` of a program with none cited; "best match").
- **The false alarms are the weak side.** About one in five true sentences was flagged, for reasons such as "the evidence does not state that the hospital published the study" for a publication the program has. A reader of the review has to treat a flag as "look at this", not "this is wrong".
- **Supervised runs** (`data/synthetic/review_runs/`, three live runs of the ten candidates): the recommendations passed the answer key in 30 of 30 runs (first recommendation acceptable, no forbidden program, tool budget kept), as the agent alone does. The reviewer flagged 14 of 29 recommendations and 18 of 60 sentences. These runs did not contain the "fits your lack of visa needs" sentence (this time the agent wrote "the candidate does not need a visa, and the program accepts J-1", which the reviewer flagged as `partly` in one run), so the live behavior on that error is measured only on the fixed key.
- Cost in time: the reviewer is one extra model call per recommendation, about one second each (23 reviews took 22 seconds).
- A pilot run on the key before these three found one wrongly labeled constructed sentence (it said "improved", a causal word, and was labeled `supported`). The sentence was reworded and all three runs above were made on the corrected key. The reviewer's prompt was not changed after any run.

What this does not show: 50 sentences from 23 rationales, labeled by the person who built the checker, cannot give a rate that would hold on other rationales. It shows that the checker can catch the error that motivated it and that it over-flags.
