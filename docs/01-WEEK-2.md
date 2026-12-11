# Week 2 — 1–7 December 2026

Goal: finish the LangGraph part of HF Unit 2; get the eval harness v1 (the `add-eval-harness` change) working.
Total time: ~14–16 hours (about 2–3 hours per day). Calendar dates follow the original plan; real progress is tracked in `PROGRESS.md`.

Prerequisites (from Week 1): `openspec/changes/add-eval-harness/` is ready, `data/synthetic/records.jsonl` holds 5 records.

## Tuesday 1 Dec — Unit 2 intro + project setup (2 hours)
- [ ] HF Agents Course Unit 2 intro: comparison of the frameworks (smolagents, LlamaIndex, LangGraph); why LangGraph? (https://huggingface.co/learn/agents-course/unit2/introduction — open the link and verify)
- [ ] Harness skeleton: `tasks.md` group 1 — `evals/` package and test folder, check that `pytest` runs; decide where dependencies live and write it in `evals/README.md`

## Wednesday 2 Dec — LangGraph basics (2.5 hours)
- [ ] Unit 2 LangGraph section: state, node, edge, conditional edge
- [ ] Short notes (paper or `learning/hf-agents-course/unit2-notes.md`)
- [ ] Run an example graph in your own environment (Gemini, via LiteLLM or the LangChain Gemini connector) under `learning/hf-agents-course/`

## Thursday 3 Dec — Record model (3 hours)
- [ ] `tasks.md` group 2: pydantic models (candidate, faculty, publication, draft, expected, record)
- [ ] JSONL loader: errors with line number and field name, duplicate id check
- [ ] Tests: valid record, missing field, wrong type, duplicate id
- [ ] Does `data/synthetic/records.jsonl` load with the loader?

## Friday 4 Dec — Checks 1: grounding (3 hours)
- [ ] `tasks.md` 3.1–3.3: result model, citation extraction (author-year, `Surname (Year)`, identifier), grounding check
- [ ] Build the faulty examples (fabricated citations) inside pytest; do not put them in the dataset
- [ ] Decide the open question: will the "your 2022 trial with..." form (rec-001) be supported, or is it a known limit? Write the decision in `design.md`

## Saturday 5 Dec — Checks 2 + runner (3 hours)
- [ ] `tasks.md` 3.4–3.5: length, greeting and banned-phrase checks and their tests
- [ ] `tasks.md` group 4: runner, terminal report, JSON results file, exit-code policy (grounding → 1, usage error → a different code)

## Sunday 6 Dec — Put it together + HF Unit 2 continued (3 hours)
- [ ] Run the harness on `data/synthetic/records.jsonl`: all 5 records should pass, exit code 0
- [ ] `tasks.md` 6.1–6.2: `evals/README.md` (what it measures, how it works, known limits) and the CI workflow (pytest + harness)
- [ ] The rest of HF Unit 2 (or the quiz); record certificate/progress

## Monday 7 Dec — Wrap-up (1 hour)
- [ ] `openspec validate add-eval-harness --strict`; when the tasks are done, `/opsx:archive`
- [ ] `PROGRESS.md` is up to date
- [ ] Create the Week 3 file (`01-WEEK-3.md`) together (HF Unit 3 agentic RAG + Program Fit Agent v1)

## How we work
- Teaching mode: short explanation first, you write the code, I review. Anything you want me to write, I write and say so explicitly.
- Commit after each task group; messages in English.
