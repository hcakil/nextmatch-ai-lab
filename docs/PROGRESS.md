# Progress Log

After every session: date · what was done · where we got stuck · next step.

## 2026-11-25
- Plan created; folders and documents prepared.
- Next step: Week 1, Wednesday — setup (`docs/01-WEEK-1.md`).

## 2026-11-27
- Setup: uv environment under `learning/` (Python 3.12), `.gitignore`, `.env.example` (Gemini).
- HF Agents Course Unit 1 completed → **basic certificate earned**.
- First agent: `learning/hf-agents-course/first-agent/` — smolagents CodeAgent, Gemini through LiteLLM instead of the paid HF model in the course template; tools: time zone, web search, page visit.
- Left open: `git init` not done; Python basics review + FastAPI service (Thursday task) not visible; Unit 1 notes not written.
- Next step: `git init` + first commit; then the OpenSpec spec for `evals/` and 5 synthetic example records (Week 1 Sunday task, brought forward).

## 2026-12-03
- Unit 1 certificate saved: `learning/hf-agents-course/unit1-certificate.webp` (Fundamentals of Agents, dated 2026-11-27).
- `learning/python-basics/`: FastAPI service (`/health`, `/echo` with pydantic models, empty message -> 422), 3 pytest tests passing, `async_demo.py` (sequential 3.0s vs `asyncio.gather` 1.0s).
- Unit 1 notes stay on paper (not in repo).
- Still open for Week 1: Python tutorial reading (dataclass, typing), OpenSpec spec for `evals/` + 5 synthetic records, Week 2 file.
- Next: `openspec init`, then the `evals/` spec.

## 2026-12-08
- OpenSpec initialised (`openspec/`, `.claude/` skills and commands) with project context in `openspec/config.yaml`.
- Change `add-eval-harness` written and validated (`openspec validate --strict`): proposal, 3 specs (`eval-records`, `eval-checks`, `eval-runner`), design, tasks.
- Decisions: harness only scores ready-made drafts; v1 checks are rule-based (grounding of citations, length/tone); grounding failure exits with code 1, length/tone only reported; personalization (LLM-as-judge), cost and latency deferred; offline regression eval, not a live guardrail.
- Known limit recorded: grounding checks citations only, not claims about findings.
- Still open for Week 1: Python tutorial reading check, 5 synthetic records, Week 2 file.
- Next: write the 5 synthetic records, then `/opsx:apply` for the harness code.
- Wrote `rec-001` in `data/synthetic/records.jsonl` (fictional candidate, faculty and publications; ids prefixed `SYN-`). Synthetic on purpose: no real researchers in a public repo, and ground truth stays known and stable for CI. Production uses real PubMed; the harness only needs PubMed-shaped input.
- Open question noted in `design.md`: citation form "your YYYY trial with ..." versus the author-year pattern.
- Next: write `rec-002` to `rec-005` (different specialties and citation styles), then Week 2 file.
- Wrote `rec-002` to `rec-005` (Pediatrics, Surgery, Neurology, Psychiatry). Citation styles covered: identifier (`SYN-0003`), "Surname et al., Year", no citations, "Surname (Year)". All drafts are 141-154 words and cite only listed publications. Note: `tasks.md` 5.1 is therefore already done in data terms; the loader and checks are still to be written.
- Next: Week 2 file, then `/opsx:apply` for the harness code.
- Week 2 file created (`docs/01-WEEK-2.md`), written as if on the planned dates (1-7 Dec); real progress is tracked here. It maps the `add-eval-harness` tasks onto days and adds HF Unit 2 (LangGraph).
- Week 1 now only has the Python tutorial reading check open (done on paper by Hazim).
- Harness progress (`add-eval-harness`): `evals/` has its own uv project (pydantic, pytest); `models.py` (Candidate, Faculty, Publication, Expected, Record), `loader.py` (line-numbered errors, duplicate-id detection), 8 tests passing. Tasks 1.1-1.2 and 2.1-2.3 done.
- Next: checks (task group 3), starting with citation extraction and grounding.
- Checks done (`add-eval-harness` group 3): `results.py`, `citations.py`, `checks.py` (grounding, length, greeting, banned phrases); fabricated-citation cases built in pytest, not in the dataset. 46 tests passing. Open question about "your YYYY trial" citation form is still undecided; `rec-001` pins the current behaviour (not extracted) in a test.
- Next: runner (group 4): terminal report, JSON results file, exit-code policy.
- Harness CLI done (`add-eval-harness` group 4): `cli.py`, `__main__.py`, exit codes 0 / 1 (grounding failure) / 2 (usage error), `--output` JSON. 63 tests passing; `python -m evals data/synthetic/records.jsonl` exits 0. Groups 1-5 complete; remaining: README (6.1) and CI (6.2).
- Big picture agreed: finish harness, then HF Unit 2-3, then spec and build the Program Fit Agent, then extend the harness to score agent output, then MCP.
- Language decision: chat with Hazim stays in Turkish; everything in the repo is English. All `docs/*`, `README.md` and `CLAUDE.md` translated to English.
- Harness README written (`evals/README.md`) and GitHub Actions workflow added (`.github/workflows/ci.yml`: `uv sync --locked`, pytest, harness on the synthetic dataset, results uploaded as an artifact). The workflow has not run yet: nothing is pushed to GitHub. All `add-eval-harness` tasks are done; remaining: archive the change.
- Decision: free-form citation forms such as "your 2022 trial with ..." stay unsupported in v1 (documented known limit, pinned by a test); a partial year-match check or an LLM judge can be a later change.
- `add-eval-harness` archived as `2026-12-11-add-eval-harness`; the three specs now live in `openspec/specs/` (`eval-records`, `eval-checks`, `eval-runner`).
- Next: first GitHub push after a privacy check (private planning notes are kept out of the repo), then HF Unit 2-3 (Hazim), then the `agent/` spec.
- First push: private GitHub repo `hcakil/nextmatch-ai-lab` (branch renamed `master` -> `main`). Privacy scan before the push: no keys, no real emails, no `.env` tracked, commit author is the GitHub noreply address. First CI run succeeded (uv sync, pytest, harness on the synthetic dataset, artifact upload), so the pinned action versions work.
- Before making the repo public: decide what to do with the private planning notes and `learning/` (course exercises, certificate image showing only "P" as the name).

## 2026-12-11 (session 2)
- HF Agents Course Unit 2.3, first LangGraph example: `learning/hf-agents-course/langgraph-email/email_workflow.py` (Alfred's email workflow, Steps 1-5), ported from OpenAI to Gemini (`langchain-google-genai`, `response.text` instead of `response.content`).
- Bug found: legitimate emails were sometimes marked as spam (7 of 15 runs on the same email). Cause: the course parses free text with `"spam" in text and "not spam" not in text`, which misfires on phrases like "no spam indicators" or "isn't spam". Fix: `model.with_structured_output(Classification)` with a pydantic schema (`is_spam`, `spam_reason`, `category`). After the fix: 0 of 15 false positives.
- Step 6 done: Langfuse tracing (`CallbackHandler` passed through `config={"callbacks": [...]}`, `flush()` at the end). Keys live in `learning/.env`; `.env.example` has the empty template. Traces, latency and cost are visible in Langfuse Cloud. Only synthetic emails are sent there; real data must never be traced to the cloud.
- `visualize_graph.py` prints the graph as Mermaid text (`draw_mermaid()`), because `draw_mermaid_png()` only shows an image in a notebook.
- Process rule added to `CLAUDE.md`: do only what was asked; report anything else and ask first.
- Next: Unit 2.3 "Document Analysis Graph" (vision + tools, `ToolNode`, `tools_condition`), then Unit 3 and the `agent/` spec.

## 2026-12-11 (session 3)
- HF Agents Course Unit 2.3 "Document Analysis Graph" done: `learning/hf-agents-course/langgraph-email/document_agent.py` (ReAct loop with `ToolNode` and `tools_condition`; tools `divide` and `extract_text`), ported from OpenAI to Gemini. Example 1 (`divide`) and Example 2 (vision: dinner shopping list from `Batman_training_and_meals.png`) both give the expected answers.
- Differences from the course: `parallel_tool_calls=False` removed (OpenAI-only, Gemini rejects it); image path built from `Path(__file__).parent` so the script runs from any cwd; Mermaid text printed instead of `display(Image(...))`.
- Gemini returns `content` as a list of blocks, so `pretty_print()` shows the raw list; `m.text` would give plain text (not changed).
- The course image is not committed (`.gitignore`); download it from `https://huggingface.co/datasets/agents-course/course-images/resolve/main/en/unit2/LangGraph/Batman_training_and_meals.png`.
- Certificates: Unit 2 has no certificate or required quiz (fundamentals needs Unit 1; completion needs Unit 1, a use-case assignment and the final challenge, per the course's Unit 0 page). Units 2.1 (smolagents) and 2.2 (LlamaIndex) were skipped on purpose; 2.2 Workflows and the smolagents Retrieval Agents are the most relevant if RAG proof is needed later.
- Stuck: VS Code froze while downloading the image; the file on disk was intact.
- Next: Unit 3, then the `agent/` spec with OpenSpec.

## 2026-12-11 (session 3, part 2)
- Week 3 file created (`docs/01-WEEK-3.md`). Working mode changed in `CLAUDE.md`: from "Hazim writes, Claude reviews" to "Claude writes in small steps after a short explanation, Hazim reviews" (time is short).
- HF Unit 3 (agentic RAG), guest-info tool: `learning/hf-agents-course/unit3-gala/retriever.py` (dataset `agents-course/unit3-invitees`, `BM25Retriever`, `guest_info_tool`). Retrieval checked without an LLM.
- Finding: `BM25Retriever` returns the top k documents even when their score is 0 (measured: query "Tesla" gives Tesla 0.67, the other two guests 0.0, all three returned), so the "No matching guest information found." branch never runs. This is a gap in the course code; for the Program Fit Agent catalog, filter zero-score results or use a score threshold. Not changed in the exercise.
- `langchain-community` prints a deprecation warning (being sunset); fine for the course, prefer a standalone BM25 or embeddings for the agent.
- `learning/hf-agents-course/unit3-gala/app.py` written (LangGraph + Gemini + `guest_info_tool`) but NOT run yet.
- Dependencies added to `learning/pyproject.toml`: `datasets`, `langchain-community`, `rank-bm25` (`ddgs` was already there).
- Session ended. Still open in Unit 3: run `app.py`, then `tools.py` (web search with DuckDuckGo, dummy weather, Hub stats) and add all tools to the agent. Optional exercise: conversation starters for guests (suggested: system prompt, not the tool).
- Next: run `app.py` and check the tool call; write `tools.py`; then the `add-program-fit-agent` spec (OpenSpec).

## 2026-12-12
- HF Agents Course Unit 3 (agentic RAG) done: `learning/hf-agents-course/unit3-gala/` has `retriever.py` (guest info, BM25), `tools.py` (DuckDuckGo search, dummy weather, Hub stats) and `app.py` (LangGraph + Gemini, 4 tools, 5 example questions, memory by passing earlier messages into the next `invoke`).
- Where agentic RAG sits: retrieval = `guest_info_retriever` (BM25); generation = the model answering from the tool message; "agentic" = the model decides per question which tool to call (`tools_condition` loop), not an automatic search on every question.
- Course code vs current libraries: `list_models(..., direction=-1)` fails on `huggingface_hub` 2.5.0 (`direction` removed); `sort="downloads"` alone returns the most downloaded first. Course example outputs (e.g. `esmfold_v1`) are old snapshots; `facebook/contriever` came back instead.
- Observations for the Program Fit Agent and the eval: (1) Gemini sometimes skips a tool the course expects (no web search for "recent advancements in wireless energy"), and then adds unretrieved content (Wardenclyffe, AC) from its own knowledge, so ungrounded claims need a check; (2) BM25 returns zero-score documents, so the "no match" branch never runs; (3) tool arguments arrive as `__arg1` for plain-function `Tool(...)` wrappers, harmless; (4) memory worked: "she" was resolved from the earlier messages and the answer stayed honest (no invented current projects).
- DuckDuckGo search needs no key but failed once with a DNS error (network, not code) and worked on the next run; fine for learning, not for production.
- Not done on purpose: optional exercises (news tool, conversation starters); Unit 4 (final challenge, benchmark >= 30% for the completion certificate) stays in Week 6.
- Next: `/opsx:propose add-program-fit-agent` (spec first), then the `agent/` skeleton.

## 2026-12-12 (session 2): Program Fit Agent v1 (`add-program-fit-agent`)
- Spec proposed, approved and implemented in one day: `agent/` (own uv project), 16 fictional programs and 22 fictional papers in `data/synthetic/`, three candidate files in `data/synthetic/candidates/`. 71 tests, none calls a model (a scripted fake model stands in).
- Working mode changed in `CLAUDE.md`: Claude writes the code in small steps and Hazim reviews.
- Design choices that matter later: the rules (program exists, visa fits, sources belong to the program, no duplicate) are enforced in code after the model answers, not by the prompt; the final answer is a pydantic structure with program id, rationale and source ids, so the eval harness can score it without parsing prose; ranks are assigned by code from the model's order.
- Found while building: BM25 gives a word found in exactly half of the documents a weight of zero, so "match" is decided by word overlap and BM25 only orders the matches; the course's zero-score problem is closed by the same rule. Added a small suffix-stripping step so "monitor" matches "monitoring" (a first version turned "caring" into "car"; fixed by keeping at least four letters). Synonyms ("cardiac" and "heart") are deliberately not matched.
- Live runs (Gemini 2.5 Flash, 3 candidates, 2026-12-12), input for the scoring change:
  - `cand-001` (internal medicine, J-1): PRG-001, sources PRG-001, SYN-1001, SYN-1002; 2 tool calls (search with specialty and visa filters, then publications).
  - `cand-002` (pediatrics, H-1B): PRG-005 (the only pediatrics program that accepts H-1B), source SYN-1007; 2 tool calls.
  - `cand-003` (dermatology, no program in the catalog): empty list with a reason; 11 searches, several unrelated ("medicina", "Surgery").
  - Searched first in all three runs (no skipped search, unlike the Unit 3 web-search case). Nothing rejected by validation. No unsupported claim noticed when reading the three rationales, but this was a read, not a claim-level check, and three runs say little.
- Not done on purpose: scoring the agent with the harness and CI (next change, Week 4), CV tool, embeddings, memory, MCP.
- Next: commit and push; decide what the harness change needs from the result shape (for example a record format for candidate plus expected programs); then archive `add-program-fit-agent`.

- Stress runs after the first live runs (same day): added `cand-004` (cardiac wording that the catalog does not use) and `cand-005` (a visa no program accepts). `cand-005` behaved: empty list, honest reason, no invented program. `cand-004` showed two limits: (1) the keyword search misses synonyms; the model searched "cardiac" and "cardiology", got nothing, then used a broad search and read the results itself (works at 16 programs, not at scale); (2) the rationale said the program "directly aligns" with arrhythmia research the program never mentions (an ids-only validator cannot catch this).
- Two small fixes: a prompt rule to claim only the overlap shown by tool results (3 of 3 runs afterwards used "adjacent", "partial" or "minimal overlap"), and an empty search now tells the model to try synonyms or a broader query (the run needed 2 searches instead of 3 to 5; 2 runs only). Neither is verified by code; both are input for the scoring change: a claim-level check and a record format with expected programs per candidate.
- `add-program-fit-agent` archived as `2026-12-12-add-program-fit-agent`; its specs `program-catalog` and `program-fit-agent` now live in `openspec/specs/` (5 specs in total).
- CI: workflow renamed `ci`, new `agent` job (`uv sync --locked`, `uv run pytest`, scripted model, no key); new `agent/tests/test_real_data.py` checks the committed synthetic data (catalog loads, stress-test conditions hold, only fictional institutions, no `@` or links). Pushed; the first run of both jobs passed (78 agent tests). GitHub warns that the pinned actions run on Node.js 20.
- `docs/01-WEEK-4.md` created: score the agent with the harness (spec `add-agent-eval` first), saved outputs replayed in CI, README results table, HF bonus on observability and evaluation.
- Next: `/opsx:propose add-agent-eval`.

## 2026-12-13: scoring the Program Fit Agent (`add-agent-eval`)
- Implemented `add-agent-eval` (spec committed first): `python -m evals agent <cases> <runs-dir>` scores saved agent runs with five rule-based checks. `expected_program` and `forbidden_programs` decide the exit code; `clean_output`, `search_first` and `tool_budget` only report. `python -m agent <candidate> --save <dir>` writes a run with the model name and a prompt version (a hash of the instruction text and tool descriptions, so editing the prompt changes it). The draft-scoring command is unchanged.
- Data: ten synthetic candidates (five new: a neurology match, a psychiatry match, a pediatrics visa trap, a surgery near-miss where the tier 1 program is the wrong one, a radiology case with no program but a neuroimaging near-miss), `agent_cases.jsonl` (answer key with a note per case), and three live runs of Gemini 2.5 Flash (`agent_runs/baseline`, `repeat-1`, `repeat-2`). CI replays `baseline` (no model, no key).
- Result: first choice right and no forbidden program in 30 of 30 runs; `clean_output` and `search_first` 30 of 30; `tool_budget` 8 of 10 in every run. The two failures are always the no-program specialties: dermatology 17, 8, 8 searches and radiology 7, 8, 7 against a budget of 6. The agent does not know when to stop searching after "no match". Recommendation lists vary between runs for three candidates (a second program added or dropped); the first choice never changed.
- Reading the baseline found what the harness cannot see: one rationale called a paper on inhaled-steroid adherence a "school-based program", and one said a J-1 program "fits your lack of visa needs". Both passed. A claim-level check (probably an LLM judge) is the next change; it should start from these two examples.
- Fix candidates, not done: a prompt rule to stop after a few failed wordings on a no-match, or a hard search limit in code; the cases' budget of 6 was a guess and could be revisited with the numbers above.
- Not done on purpose: claim-level check, live agent runs in CI, cost and latency, ranking metrics beyond the first choice.
- Next: review and commit the Group 6 changes, push, then the Week 4 plan items that remain (HF bonus unit on observability and evaluation, Langfuse) and archive `add-agent-eval`.

## 2026-12-13 (session 2): tracing the agent in Langfuse (`add-agent-tracing`)
- Observability bonus unit (HF Bonus Unit 2) read through its three pages (intro, concepts, notebook); the notebook is smolagents-only, so the ideas were applied to the LangGraph agent instead of running it. Offline evaluation (a fixed dataset, repeated runs, CI regression) was already done by our own harness; tracing and a judge were the missing parts.
- Spec `add-agent-tracing` written first. Implemented: `python -m agent <candidate> --trace` (opt-in; credentials checked before any model call; trace tagged with candidate id and prompt version; flushed before exit), `langfuse` added to `agent/` (explicit approval). 96 agent tests, none contacts Langfuse (a recording stand-in handler).
- Live trace of `cand-003`: 7 model calls (6 loop + 1 final structured answer) against 5 tool calls in the result; 3.6 s in total, all of it model time; input tokens grow every round (5772 input, 177 output in total); tags verified by filtering on `candidate:cand-003`. Read through the Langfuse API, not the dashboard.
- Not done on purpose: Langfuse evaluators and an LLM judge, uploading the ten cases as a Langfuse dataset, cost dashboards, tracing in CI.
- `add-agent-tracing` committed, pushed (CI green) and archived; its requirement is now in the `program-fit-agent` spec (9 requirements).
- Microsoft AI Agents for Beginners: a local reading copy (65 MB, lessons only) lives in `learning/microsoft-ai-agents-for-beginners/` and is git-ignored. The course now uses Microsoft Agent Framework (lesson 14); Semantic Kernel is not in it. Lesson 11 (MCP, A2A, NLWeb) read: only the MCP part matters; it explains host, client and server and the tools, resources and prompts primitives, but not how to write a simple server (its code sample is a long-running, resumable server, heavier than our two short tools); the official MCP Python SDK docs are the source for Week 5. Lesson 10 (observability and evaluation) was summarized by Claude but Hazim has not read it yet; it repeats the HF bonus unit, and its "agent runs in endless loops: set clear termination conditions" row matches the dermatology wandering.
- Stopped here. Where stuck: nothing blocked.
- Next: Hazim reads lesson 10; decide whether to write one short note for lessons 10 and 11; the fix pass on wandering (prompt rule or search limit, scored before and after); architecture diagram and a fuller root `README.md`; then Week 5 (MCP server, DeepLearning.AI Agentic AI) and the Week 5 file.

## 2026-12-13 (session 3): preparing the repository for public release
- Reason: publishing earlier than planned.
- Privacy review before publishing: no key-like strings in any of the 44 commits (seven common key formats), no `.env` ever tracked, no personal e-mail in the history, commits use the GitHub noreply address, data has no e-mail addresses or links.
- Changes: the private planning notes and the Unit 1 certificate image are untracked and git-ignored; `CLAUDE.md` and `docs/02-PROJECT-SPEC.md` lost the private repository paths, a self-assessment line and production-code details; `docs/03-RESOURCES.md` lost a local path; new `LICENSE` (MIT), `learning/README.md` and a full root `README.md` (architecture diagram in Mermaid, results table, what CI does and does not protect, known limits, status).
- History: rewritten with `git filter-repo` (planning notes and the certificate image removed from all commits; private repository paths and a self-assessment line replaced in `CLAUDE.md` and `docs/03-RESOURCES.md`). The repository was then recreated with the clean history; the old one is kept private as an archive (`nextmatch-ai-lab-archive`).
- `learning/` now keeps only the LangGraph email workflow; the other course exercises stay local and git-ignored.
- Not done on purpose: the MCP server (`mcp/` is not started; the README says so), CI action version bumps (Node.js 20 warning).
- Next: final check of the README, make the repository public; then the stopping rule for the no-match case and the MCP server.


## 2026-12-13 (session 4): README for a first-time reader
- Root `README.md` reordered for a reader who has 30 seconds: an "In short" list under the intro, then Results, then a new "One run, end to end" section (the recorded `cand-002` run: candidate, two tool calls, the unedited recommendation and how the answer key scores it), then the diagram and the folder table.
- The vague "two wrong or odd sentences" line now quotes the real one: in `cand-009` (no visa need) the agent wrote "It accepts J-1 visas, which fits your lack of visa needs" and passed every check.
- Correction to the session-1 note: on rereading, the `cand-002` rationale that calls SYN-1007 a "school-based adherence program" is supported by the paper's abstract, so it is not an error. Only the `cand-009` sentence is.
- Cost and latency in the README come from one traced run (`cand-003`: about 3.6 s, 6k tokens, about $0.002); saved runs do not record them yet.
- Commit messages: the co-author trailer that Claude Code adds by default was removed from the whole history; new commits are made without it.
- Next: push, make the repository public, then the stopping rule for the no-match case (scored before and after) and a non-LLM baseline scored by the same harness.

## 2026-12-13 (session 5): Microsoft concept lessons closed
- The repository is public. Lessons read from the local, git-ignored copy of Microsoft AI Agents for Beginners: 10 (observability and evaluation), 11 (agentic protocols), 12 (context engineering), 13 (agent memory), 18 (cryptographic receipts). Lessons 7, 8 and 9 were skimmed again as a refresher; lesson 3 was not reread. The notebooks were not opened (they need Microsoft Agent Framework, Azure or Mem0).
- What maps to this project:
  - Lesson 10 matches what is already built: traces and spans in Langfuse, offline evaluation with an answer key in CI. Missing here: retries and provider fallback, user feedback, online evaluation, cost per saved run. Its "agent running into continuous loops: set clear termination conditions" row is the no-match wandering.
  - Lesson 12: each search result is added to the context, and the input tokens of the traced dermatology run grew from 521 to 1300. The link to the wandering is a hypothesis (the lesson describes context distraction; the 1300 jump was not checked against the long search result).
  - Lesson 9: corrective RAG (judge the retrieved result, search again) describes the retry loop; what is missing is the rule that says when to stop.
- Not relevant here: lesson 13 (the agent has no sessions, so no long-term memory), lesson 8 (one agent with one instruction set and two tools is the "single agent is enough" case), lesson 18 (it is about signed audit trails, not about prompt injection or tool permissions; it does not cover the security of an MCP server).
- Correction: an earlier plan note described lesson 18 as general agent security. It is not.
- Next: the stopping rule for the no-match case, scored before and after against the same answer key; then the claim-level check; then the MCP server.

## 2026-12-13 (session 6): search limit for the no-match case (`add-search-limit`)
- Spec first: `add-search-limit` (proposal with non-goals, one delta requirement "Bounded tool use", design, tasks); archived at the end, main spec `program-fit-agent` now has 10 requirements.
- Changes in `agent/`: the graph counts executed tool calls and stops a run at 6 (`MAX_TOOL_CALLS`); a request that would go past the limit is dropped (so it is neither run nor in the trace) and the run goes to the final answer with a note. The empty-search message now says to try at most one or two other wordings and then answer that no program fits. The system prompt was not changed. 5 new graph tests and one rewritten tool test; agent total 101 tests. Disabling the limit check made 4 of the new tests fail, so they do measure it.
- Measured on the same ten candidates, model and prompt, three live runs (`data/synthetic/agent_runs/limit-1`, `limit-2`, `limit-3`): `tool_budget` 8 of 10 became 10 of 10 in all three runs, the other four checks stayed 10 of 10, the first choice of every candidate was unchanged. Dermatology 17, 8, 8 tool calls became 3, 2, 2; radiology 7, 8, 7 became 3, 4, 3. Gemini accepted the extra note message before the final request.
- Not known: which of the two changes did the work. The most any new run used was 6 (one run), and a dropped request is not saved, so it is not known whether the limit ever fired live; the drop most likely comes from the message. The limit is shown only by unit tests.
- Known: the saved `prompt_version` is the same for the old and the new runs (it hashes the prompt and the tool descriptions, not the graph or the text a tool returns); the run folder name tells them apart. Candidates that really need more than 6 calls would be cut off.
- READMEs (root and `agent/`) updated with the before and after table. CI still replays `baseline` only.
- Next: claim-level check of rationales (probably an LLM judge; the `cand-009` sentence "accepts J-1 visas, which fits your lack of visa needs" is the first example); then the MCP server in `mcp/`.

## 2026-12-13 (session 7): code version in saved runs (`add-code-version`) and CI follow-up
- Review of session 6 found three things: a leftover "three runs" sentence, `prompt_version` not covering the graph or the tool text (so the runs before and after the search limit looked like the same version), and CI still replaying the pre-limit `baseline`. Fixed: the wording; CI now replays `limit-1`; and a new field.
- Spec first: `add-code-version`. A saved run now carries `code_version`: first 8 hex characters of SHA-256 over `ast.dump(ast.parse(source))` of `graph.py`, `tools.py`, `catalog.py`, `validation.py`, `prompt.py` and `models.py`. Comment and whitespace edits do not change it; any code edit (including a docstring or a renamed variable) does. `prompt_version` is unchanged. Agent tests: 108.
- Not done on purpose: the 60 existing runs were not backfilled (they have no `code_version`; the READMEs say so); the `evals` report does not show it and CI does not compare it (a comparison would force a new live run after every code edit).
- Known gaps: the data files are not part of either version; `ast.dump` output may differ between Python minor versions, so only runs made under the same Python (3.12) are comparable.
- Next: the MCP server (`mcp/`), then the claim-level check of rationales.


## 2026-12-13 (session 8): Week 5 start, spec for the MCP server (`add-mcp-server`)
- The Week 5 plan (`docs/01-WEEK-5.md`) was pushed. Day 1 done: current MCP docs read, then the change `add-mcp-server` written (proposal with non-goals, delta spec `mcp-server`, design, tasks); `openspec validate add-mcp-server --strict` passes. No code and no dependency added; the change is not committed yet.
- Confirmed by checking PyPI directly: `mcp` 2.3.0, released 2026-10-02, Python >=3.10. Read from the docs by a helper but not yet run here: the server class is `MCPServer` (`FastMCP` was renamed), the specification revision is 2026-07-28 with stdio and Streamable HTTP, the SDK has an in-process `Client` for tests, and a tool returning structured content also returns it as JSON text. The first implementation task must run these before more code is written.
- Decisions in the spec: two read-only tools (`search_programs`, `get_program_publications`) and one catalog resource; stdio only; `mcp/` is its own uv project with a path dependency on `agent/` (the catalog, loader and models import only pydantic and rank-bm25, so `agent/` does not change); validated inputs, result limit 1 to 10 (default 5), unknown id is a tool error.
- Decided: the server's no-match message only describes the result ("no program matched; the search matches words, not meaning"). The agent's message tells the model to retry and then stop; that stays in the agent, and design.md says why they differ.
- Risk: the path dependency installs the agent's model libraries into the `mcp/` environment. Task 1.1 checks `uv sync --locked` (also in CI) before more code is written.
- Next: commit the spec, then `/opsx:apply add-mcp-server` from task 1.1 (adding the `mcp` dependency needs explicit approval).

## 2026-12-15 (session 9): the MCP server (`add-mcp-server`)
- Spec committed (the no-match message stays descriptive; `design.md` says why it differs from the agent's). Then built in four commits: the `mcp/` project, `search_programs`, `get_program_publications` and the catalog resource, then README and CI.
- SDK facts confirmed by running them before more code was written: `mcp` 2.3.0 with `MCPServer` and `ToolAnnotations` from `mcp.types`; an in-process `Client(server)`; arguments rejected by the type constraints come back as `is_error` results before the function runs; `ToolError` gives an error result with its message; a returned pydantic model fills both `structured_content` and a JSON text block; resources list and read as expected. The path dependency (`agent = { path = "../agent", editable = true }`) resolves with `uv sync --locked`.
- 34 tests in `mcp/`, all through the in-process client plus subprocess runs for the start-up errors. Removing the result slice, the blank-text check and the character pattern made 6 of them fail, so they do measure those rules.
- Manual run with a real client (Claude Code, started with `--mcp-config` and `--strict-mcp-config`, so no saved configuration changed): the server connected; the client called `search_programs` ("infectious disease", visa J-1, max 3) and `get_program_publications` for the first program, both returned structured results with no error. The client noticed that `visa` takes one value and searched J-1 only. The single hit (PRG-014) matched on the word "disease" in "chronic disease self-management", which is how the keyword search works.
- Not done: the screenshot or recording the Week 5 plan asked for (the run is recorded as text here and in `mcp/README.md`). The agent is not yet run through the server (Day 6 of the plan, its own change).
- Next: CI result for the `mcp` job, archive `add-mcp-server`, then the agent through MCP scored against `limit-1`.

## 2026-12-15 (session 10): the agent through the MCP server (`add-agent-via-mcp`)
- Spec first: `add-agent-via-mcp` (proposal with non-goals, delta spec `agent-mcp-run`, design, tasks). Decided with the owner: three live runs instead of the one the plan asked for (one run cannot tell a transport effect from model variation); the model gets the agent's own tool descriptions, not the server's (so the instructions stay identical); a search the server rejects reaches the model as an empty result and is counted.
- Found while building: the agent's search tool turns a program list into text and has no place for an error, and the graph's tool node re-raises every error except invalid-argument ones (read in the installed `langgraph`). So a rejected search could not be shown to the model as an error without changing `agent/`. The spec was changed before the code was written, and the cost is stated in the READMEs.
- Built in `mcp/` with `agent/` unchanged: `McpCatalog` (a `Catalog` whose search and publications lookup ask the server), `McpBridge` (a background event loop that keeps one stdio session open for a sync graph) and the command `python -m mcp_server.agent_run`. 52 tests in `mcp/`; a test checks that the tool names, descriptions and schemas, and so `prompt_version`, equal the local ones, and that the server process gets no model key.
- Live results (`data/synthetic/agent_runs/mcp-1`, `mcp-2`, `mcp-3`, 2026-12-15, `gemini-2.5-flash`, prompt `5d2c1a66`, code version `aa45d8e7`): all five checks 10 of 10 in all three runs, same as `limit-1` to `limit-3`; the first choice of every candidate is identical in all six runs. Tool calls over 30 runs: 89 local, 86 through the server; most in one run 6 and 5. Of 53 searches, none returned the server's cap of 10 programs and none was rejected.
- Not known: whether the server's limits would change a result, because no run reached one; whether a small effect exists (ten candidates, three runs, synthetic data). The model did not see the server's own tool descriptions.
- Known gap: `code_version` hashes the agent's modules only, so it does not cover the bridge; the commit ties the runs to the bridge code.
- Next: review the diff, commit, push; then the sync and archive of `add-agent-via-mcp` (task 4.2), the week wrap-up and the Week 6 file.

## 2026-12-24 (session 11): the chat service (`add-chat-service`)
- Spec first: `add-chat-service` (proposal with non-goals, four delta specs `chat-conversation`, `chat-api`, `chat-eval`, `chat-packaging`, design, tasks); approved by the owner, then built in a new top-level folder `chat/` (approved; `CLAUDE.md` lists it). `fastapi`, `uvicorn` and `httpx` (dev) were added with the owner's approval.
- Built with `agent/` unchanged (path dependency): the profile with three visa states and the merge in code; fixed questions for a missing specialty or visa (the decision that something is missing is plain code, the model only reads a message into profile updates); the turn that runs the existing agent and builds the reply from its validated result; follow-ups with the agent's two tools plus a read-only `list_programs_by_state` tool, a limit of 6 tool calls and a check that every program and publication id in the reply exists and was shown in the session; the FastAPI service with validation, one error format, a bounded in-memory session store (30 turns, 1000 sessions, 60 minutes idle, one request at a time per session); one JSON log line per request without message text; optional Langfuse tracing (`CHAT_TRACE=1`); `python -m chat.run_cases` and `python -m evals chat`; `chat/Dockerfile`, a root `.dockerignore` (an allowlist) and a CI job `chat`.
- Tests: 143 in `chat/` (scripted model, no key), 152 in `evals/`. Removing each of the main rules (the missing-field decision, the rerun rule, the id check, the tool limit, the turn cap, the session lock, message text in logs, the answer-key check) made at least one test fail.
- Found while building: an empty session store counted as false (`store or SessionStore()` replaced a store passed in with a new one); the id check let an id that appeared only in a tool error through (a test was added); a tuple cannot be registered as an exception handler.
- Live run (`data/synthetic/chat_runs`, 4 scripted conversations, `gemini-2.5-flash`): all five checks passed in all four conversations after one fix. The first run (`chat_runs_first`) had one conversation where "Is there any program in Ohio?" was read as the candidate's preferred state, so the agent ran again instead of the state tool answering. The reading instruction was changed and the conversations were run again. The fix was made on the same four conversations, so it shows the fix works for that case, not that messages are read correctly in general; four conversations are not a rate.
- Deviations from the plan, all small: the follow-up loop runs the tools directly because the langgraph tool node needs a running graph (design.md says so); `evals chat` also reports `turn_statuses` (not blocking; added to the spec); the service imports the Google SDK's error class directly, which comes through `agent`'s dependency and is not listed in `chat/pyproject.toml`; run locally, the agent's loader also reads `agent/.env`, so the spec's "only from the environment" is exact only for the image.
- Not verified: Docker is not installed on this machine, so the image was never built here; its steps were reproduced by hand in a clean folder with the same layout (locked install without test tools, Python 3.12, no `.env`) and `/health` answered. The first real build is the CI job `chat`. Tracing was tested with a stand-in handler; nothing from the service was sent to Langfuse. Errors inside the agent's final-answer step are reported as invalid output (502) even when the cause is the network, because that step is in `agent/`.
- Next: review the diff, commit, push and read the CI result of the `chat` job (fix the image if the build fails); then the multi-agent change and the Week 5 bookkeeping.

## 2026-12-28 (session 12): ship the chat service, the public demo guardrails and the reviewer
- **Shipped the chat service.** The uncommitted work of session 11 was committed in five groups and pushed; CI was green, including the new `chat` job: the image built on its first try, started without a key and answered `/health`.
- **Public demo (`add-chat-demo-deploy`, spec first).** Added to `chat/` without a new dependency: daily limits per client IP (default 20) and for the whole service (default 300), UTC days, counted before the model call, answered with a 429 `demo_limit_reached` in the existing error format with `Retry-After`; the client IP is read from `X-Forwarded-For` counting `CHAT_TRUSTED_PROXY_HOPS` entries from the right, so a caller cannot choose its own counted address; CORS only for origins in `CHAT_CORS_ORIGINS`; a one-file chat page at `/` (no framework, replies inserted as text, a Content-Security-Policy header); `/docs` on; `render.yaml` (free plan, Docker, health check, the key is entered in the Render dashboard); `python -m chat.run_cases --url` to play the scripted conversations against a running service. 174 tests in `chat/` at that point.
- **Not done yet:** the Render deploy itself (the owner's dashboard step), so the live URL, the check of the proxy-hops setting and the scripted conversations against the public URL are open (task 3.3 of the change, Week 6).
- **Multi-agent review (`add-multi-agent-review`, spec first, archived).** New folder `review/` (path dependency on `agent/`, no third-party dependency): a LangGraph supervisor whose routing is code, the unchanged Program Fit Agent as the recommender, and a reviewer that gives each sentence of a rationale a verdict (supported, partly, unsupported) with a quote; rules in code (one verdict per sentence, a quote must occur in the evidence or the verdict becomes unsupported). A claim key of 23 rationales and 50 hand-labeled sentences (15 from saved runs, 8 constructed with one injected fault each); `python -m evals review` scores saved reviewer runs; the supervised runs are scored with the existing `evals agent`.
- **Live results (gemini-2.5-flash, three runs each).** Reviewer on the key: flagged 12 of 14 bad sentences in every run (all four `cand-009` visa sentences and all seven injected faults every time; the same two borderline labels missed), but also 7–8 of 36 true sentences (about one in five). Supervised runs on the ten candidates: 30 of 30 runs passed the answer key; the reviewer flagged 14 of 29 recommendations. The reviewer's prompt was not changed after any run; one pilot run found a wrongly labeled constructed sentence (a causal verb labeled supported), which was reworded before the three final runs.
- **Chat integration.** `CHAT_REVIEW=1` reviews each recommendation turn and adds a line per unsupported sentence to the reply (the agent's sentence and a verdict, not the reviewer's text) and a `review` field; a failed review does not fail the turn. Off by default and off on the demo because of the false alarms.
- **CI.** New job `review`; the `evals` job replays one saved reviewer run (fails if the `cand-009` visa sentence is not flagged) and one saved supervised run against the answer key; the chat image now also contains `review/`.
- Tests: evals 160, agent 108, mcp 52, review 30, chat 181. Week 4 and Week 5 files ticked against the code; `docs/01-WEEK-6.md` created.
- Next: the Render deploy and its checks, the held-out part of the claim key, and the open learning items (Week 6).
