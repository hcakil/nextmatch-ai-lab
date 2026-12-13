# Week 4 — 15–21 December 2026

Goal: score the Program Fit Agent with the eval harness, run that in CI, and put a results table in the README. Learning side: HF bonus unit on observability and evaluation, plus the Microsoft concept lessons.
Total time: ~14–16 hours (about 2–3 hours per day). Calendar dates follow the original plan; real progress is tracked in `PROGRESS.md`.

Prerequisites (from Week 3): `add-program-fit-agent` is archived (specs `program-catalog` and `program-fit-agent` in `openspec/specs/`), `agent/` runs live with `python -m agent <candidate.json> [--json]`, CI runs the `evals` and `agent` jobs, 78 agent tests pass.

Note on sources: the HF bonus units are listed in the course syllabus on https://huggingface.co/learn/agents-course/unit0/introduction (Bonus 2: Agent Observability and Evaluation). Open the bonus unit's own page and check its current content and link before planning time around it. The Microsoft lessons are in `docs/03-RESOURCES.md`.

## What the first live runs showed (input for this week)
- The agent's output is already checkable by ids, but not by claims. A rationale said a program "directly aligns" with arrhythmia research that the program's text never mentions, and the ids-only validation passed it.
- The keyword search misses synonyms; the model sometimes recovers (broad query), sometimes may not.
- For a specialty with no program the model ran 11 searches before answering "none".
- Three or five live runs say little. The harness needs a candidate set with known good answers, and runs that are repeated.

## Mon 15 Dec — Spec: `add-agent-eval` (3 hours)
- [ ] `/opsx:propose add-agent-eval` (spec first); decisions to settle in it, with a recommendation from Claude:
  - Where the scoring lives: a new record type and checks in `evals/` (same offline, deterministic style as the draft checks), reading saved agent results as JSON
  - Record format: candidate plus expected result (programs that are acceptable, programs that must not appear, or "no match expected")
  - Checks for v1: expected program found (and at which rank), no forbidden program, every source id valid, visa respected, a search happened before the answer, number of tool calls within a limit
  - Claim-level check (does the rationale say only what the sources say): rule-based approximation or LLM judge, or leave for later
  - CI: replay saved agent outputs (free, deterministic) versus live runs (manual only)
- [ ] `openspec validate add-agent-eval --strict`

## Tue 16 Dec — Candidate set and saved outputs (3 hours)
- [ ] Grow `data/synthetic/candidates/` to about 10 candidates with expected answers (common cases, visa traps, a specialty with no program, near-miss research matches, a synonym case)
- [ ] Add a way to save a run's JSON result (the CLI already prints it with `--json`; decide the folder and file naming)
- [ ] Save a first set of live results, with the model name and prompt version noted

## Wed 17 Dec — Checks in `evals/` (3 hours)
- [ ] Record model for agent results and expected answers; loader with line-numbered errors, as for the draft records
- [ ] Implement the v1 checks with tests (including fabricated results built in pytest, not in the dataset)
- [ ] Runner output: one line per candidate, a JSON file, and the exit-code policy (which failures fail CI)

## Thu 18 Dec — Learning: observability and evaluation (2.5 hours)
- [ ] HF bonus unit on agent observability and evaluation (see the note on sources)
- [ ] Trace the agent in Langfuse with synthetic data only (the Unit 2 setup already works); compare what the trace shows with the tool-call list in the result
- [ ] Microsoft concept lessons: pick the ones about tools and evaluation; short notes

## Fri 19 Dec — CI and README (3 hours)
- [ ] Add the agent scoring to CI (replaying saved outputs)
- [ ] README results table: by model and prompt version, with pass rates per check
- [ ] Architecture diagram for the README (draft)

## Sat 20 Dec — Repeat runs and fixes (2.5 hours)
- [ ] Run each candidate several times, record the spread, and note which checks are flaky
- [ ] Fix what the scoring shows (prompt, tools, or catalog), one change at a time, and re-score so each fix has a before and after

## Sun 21 Dec — Wrap-up (1 hour)
- [ ] Archive `add-agent-eval` when its tasks are done
- [ ] `PROGRESS.md` is up to date
- [ ] Create the Week 5 file (`01-WEEK-5.md`) together (DeepLearning.AI Agentic AI course, MCP server)

## Open items from earlier weeks
- [x] Before the repo becomes public: decide what to do with `docs/00-PLAN.md` (personal job-search details) and `learning/` (course exercises, certificate image showing only "P" as the name)
- [ ] The CI actions use Node.js 20 and GitHub warns about it; bump `actions/checkout`, `astral-sh/setup-uv` and `actions/upload-artifact` when new versions are confirmed

## How we work
- Review mode: Claude writes the code in small steps after a short explanation, Hazim reads and reviews; one task at a time unless Hazim asks for a whole group.
- Spec before code: no scoring code before the `add-agent-eval` spec is validated.
- Commit after each task group; messages in English.
