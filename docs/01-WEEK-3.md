# Week 3 — 8–14 December 2026

Goal: finish HF Unit 3 (agentic RAG); write the `add-program-fit-agent` spec with OpenSpec; get Program Fit Agent v1 running on synthetic data.
Total time: ~14–16 hours (about 2–3 hours per day). Calendar dates follow the original plan; real progress is tracked in `PROGRESS.md`.

Prerequisites (from Weeks 1–2): the eval harness is done and archived (`openspec/specs/eval-*`), `learning/hf-agents-course/langgraph-email/document_agent.py` works (ReAct loop with `ToolNode`), Gemini is the model provider (`learning/.env`).

Note on sources: Unit 3 pages were checked on 11 Dec. The intro, "Agentic RAG", "Tools" and conclusion pages were readable; the pages `creating-a-rag-tool` and `creating-your-gala-agent` returned 404 at that URL. Open the Unit 3 table of contents yourself and follow its current links (https://huggingface.co/learn/agents-course/unit3/agentic-rag/introduction). Whether Unit 3 has a use-case assignment that counts toward the completion certificate is not confirmed yet: check it before spending time on it.

## Fri 11 Dec — Unit 3 reading + Week 3 plan (1.5 hours)
- [ ] Read Unit 3: use case is Alfred as a gala host (guest questions, web search, weather, Hub stats); the course says you may use any framework (smolagents, LlamaIndex or LangGraph)
- [ ] Decide which framework to use for the Unit 3 exercise (suggestion: LangGraph, since the ReAct loop is already built; LlamaIndex is the better fit if you want RAG proof)
- [ ] Find out whether Unit 3 has a certificate-relevant assignment (see the note above)

## Sat 12 Dec — Unit 3 exercise: RAG tool (3 hours)
- [ ] Build the guest-information retrieval tool (a small synthetic guest list, never real people)
- [ ] Add one more tool of your own (the course asks for a "latest news about a topic" tool)
- [ ] Run the agent with Gemini; trace it with Langfuse (synthetic data only)
- [ ] Short notes: when is RAG better than a plain prompt; what makes it "agentic"

## Sun 13 Dec — Spec: `add-program-fit-agent` (3 hours)
- [ ] `/opsx:propose add-program-fit-agent` (spec-first; Hazim writes the key decisions, Claude reviews)
- [ ] Decide in the spec: input (synthetic candidate profile), tools (program catalog search, publication search, parsed CV), output (ranked programs with rationales that cite sources), how quality is measured with the existing harness
- [ ] Decide in the spec: synthetic program catalog shape and size (`data/synthetic/`), framework (LangGraph or other), model
- [ ] `openspec validate add-program-fit-agent --strict`

## Mon 14 Dec — Agent skeleton (3 hours)
- [ ] Create `agent/` as its own uv project (like `evals/`); synthetic catalog file; loader with tests
- [ ] First tool: catalog search; test it without any LLM
- [ ] Graph skeleton: state, assistant node, tool node, loop (same pattern as `document_agent.py`)

## Open items (may spill into Week 4)
- [ ] Second and third tools (publication search, CV)
- [ ] Ranked output with citations; run the agent output through the harness checks
- [ ] `PROGRESS.md` up to date; create `01-WEEK-4.md` together (HF bonus on observability/eval, connect the agent to the eval, README results table)

## How we work
- Review mode: I write the code in small steps after a short explanation, you read and review. Anything you want to write yourself, you write and I review.
- Spec before code: no `agent/` code before the spec is validated.
- Commit after each task group; messages in English.
