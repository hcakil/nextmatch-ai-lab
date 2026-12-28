# nextmatch-ai-lab

[![CI](https://github.com/hcakil/nextmatch-ai-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/hcakil/nextmatch-ai-lab/actions/workflows/ci.yml)

An eval harness and a tool-using agent for matching international medical graduates with residency programs, built on concepts from a real product (NextMatchAI) with **synthetic data only**.

The question behind it: *when an LLM recommends a program or writes an outreach email, how do you know it is right, and how do you notice when a change makes it worse?* This repository answers it with rule-based checks that run offline, a recorded set of agent runs, and a CI job that fails when the answer is wrong.

**Try it:** the chat service runs as a public demo, [program-fit-chat.onrender.com](https://program-fit-chat.onrender.com) (placeholder until it is deployed; see [Try it live](#try-it-live)). Synthetic data only; the first reply after a pause can take about a minute.

**In short**

- A LangGraph agent recommends residency programs using two tools over a synthetic catalog. The hard rules (the program exists, the visa fits, the cited sources belong to the program) are checked in code after the model answers, not left to the prompt.
- Ten synthetic candidates, nine live runs (three before and three after the search limit, three with the agent's tool calls going through the MCP server): the first recommendation was acceptable and no forbidden program was recommended in **90 of 90** runs. One traced run took about 3.6 s and 6k tokens, roughly $0.002.
- The evals found a real failure: when no program matches, the agent gives the right answer but kept searching, up to 17 tool calls against a budget of 6. A search limit in code and a clearer "no match" message brought that to 4 or fewer in three re-runs, with no other check getting worse. Reading the runs also found a sentence with wrong reasoning that every check passed (see [Results](#results)).
- **Chat service and live demo** (`chat/`): FastAPI and Docker. It asks for a missing specialty or visa need, runs the agent and answers follow-ups; four scripted conversations were run live and are scored offline, and CI builds the image. The public demo (Render free plan) has a per-IP and a daily turn limit so it cannot use up the model key.
- **MCP server** (`mcp/`): the agent's two tools and the catalog over stdio, run with a real client and scored: the agent through the server passed the same checks as the local one in 3 of 3 runs.
- **Multi-agent review** (`review/`): a LangGraph supervisor runs the agent and then a reviewer that checks each sentence of a rationale against its evidence. On a hand-labeled key of 50 sentences it flagged 12 of 14 bad ones in each of three live runs, including the `cand-009` visa sentence every time, and it also flagged about one in five true ones (see [`review/`](review/README.md)).
- CI replays the recorded runs and conversations against an answer key, with no model call and no API key.

## Results

**Draft harness** (`evals/`): the 5 synthetic outreach records pass (`5 of 5 records fully passing; grounding failures: 0`). A draft that cites a paper not in its record fails the build: `rec-003-fabricated  grounding:FAIL (cited publication not in record: "Okafor et al., 2019")`, exit code 1.

**Program Fit Agent** (`agent/`): Ten synthetic candidates (normal matches, a visa trap, a near-miss research match, specialties with no program, a synonym case), scored against an answer key. Three live runs before and three after the search limit, all on 2026-12-13 with `gemini-2.5-flash` and prompt version `5d2c1a66`. Counts are candidates that passed, out of ten.

| Check | Before: 1 | 2 | 3 | After the limit: 1 | 2 | 3 | Fails the build |
|---|---|---|---|---|---|---|---|
| First recommendation is acceptable | 10 | 10 | 10 | 10 | 10 | 10 | yes |
| No forbidden program recommended | 10 | 10 | 10 | 10 | 10 | 10 | yes |
| Nothing rejected by the agent's own validation | 10 | 10 | 10 | 10 | 10 | 10 | no |
| Searched before answering | 10 | 10 | 10 | 10 | 10 | 10 | no |
| At most 6 tool calls | 8 | 8 | 8 | **10** | **10** | **10** | no |

![Langfuse trace of one agent run](docs/img/langfuse-trace.png)

*One `--trace` run on a no-match candidate: five tool calls and seven model calls in a single trace.*

What this says, and what it does not:

- The first choice and the traps (a visa no program accepts, a tier 1 program that is the wrong match, a neighboring specialty) were right in all 60 runs, and the first choice of every candidate was the same before and after.
- Before the limit, the only failures were the specialties with **no program**: the agent answered correctly ("none") but kept searching, 17, 8 and 8 tool calls for dermatology and 7, 8 and 7 for radiology, against a budget of 6. After it: 3, 2 and 2 for dermatology and 3, 4 and 3 for radiology.
- What changed: the graph now stops a run at 6 tool calls and goes to the final answer, and the empty-search message tells the model to try at most one or two other wordings and then answer that no program fits. The effect of the two was not separated: the most any re-run used was 6 (one run), so the hard limit probably rarely or never fired, and the drop most likely comes from the message. The limit is proven by unit tests, not observed to bite in a live run.
- Only the first recommendation is scored, and rationales are **not** checked claim by claim. In one recorded run (`cand-009`, a candidate who needs no visa) the agent picked the right program and passed every check, but wrote: *"It accepts J-1 visas, which fits your lack of visa needs."* The answer is right; the reasoning is not. A claim-level check is the next step.
- Ten candidates and three runs per version (six in all) are a small sample. These are counts, not rates.

**Through the MCP server.** The same agent, model (`gemini-2.5-flash`) and prompt version (`5d2c1a66`), with each tool call sent to the MCP server in [`mcp/`](mcp/README.md) over stdio instead of run in the agent's process. The model sees the same tool names, descriptions and result text as before; only the place where the call runs changes. Three live runs on 2026-12-15. Counts are candidates that passed, out of ten.

| Check | After the limit, local: 1 | 2 | 3 | Through MCP: 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| First recommendation is acceptable | 10 | 10 | 10 | 10 | 10 | 10 |
| No forbidden program recommended | 10 | 10 | 10 | 10 | 10 | 10 |
| Nothing rejected by the agent's own validation | 10 | 10 | 10 | 10 | 10 | 10 |
| Searched before answering | 10 | 10 | 10 | 10 | 10 | 10 |
| At most 6 tool calls | 10 | 10 | 10 | 10 | 10 | 10 |

- The first choice of every candidate was the same in all six runs. Tool calls over the 30 runs: 89 locally (most in one run: 6), 86 through the server (most: 5). Single candidates move by one call between runs in both sets, for example `cand-004` 6, 4, 5 locally and 5, 5, 5 through the server, which is the spread the earlier repeated runs already showed.
- **The server's own limits were never reached.** Of 53 searches, none returned the server's largest allowed number of programs (10) and none was rejected by its input rules. The synthetic catalog has no word that matches ten programs, and the model never wrote a query the server refuses. So these runs say nothing about what happens when a limit does bite; a rejected search would reach the model as an empty result, which a local search would not give.
- What this shows: on these ten candidates, with this model and data, moving the tool calls behind MCP did not change the scores or any first choice. What it does not show: that a small difference would be seen (ten candidates, three runs, synthetic data), or anything about a model discovering the server's own tool descriptions (the model was given the agent's, so the instructions stay the same).

**The chat service** ([`chat/`](chat/README.md)). Four scripted conversations (the visa left out, the specialty left out, everything at once and then "any program in Ohio?", and a visa trap) played live on 2026-12-24 with `gemini-2.5-flash`, then scored from the saved transcripts against the same answer key. Counts are conversations that passed, out of four.

| Check | First run | After one fix |
|---|---|---|
| Asks for exactly the missing field and recommends nothing on that turn | 4 | 4 |
| First choice of the last recommending turn is acceptable | 4 | 4 |
| No forbidden program in any turn | 4 | 4 |
| Every turn has the expected status (reported only) | 3 | 4 |
| A follow-up reply is not empty and not the "could not be checked" reply (reported only) | 4 | 4 |

- The first run found a real problem that no blocking check saw: the model read "Is there any program in Ohio?" as the candidate's preferred state, so the service ran the agent again instead of listing Ohio programs. The reading instruction was changed and the second run, the one committed, used the state tool and answered.
- The fix was made after seeing the failure, on the same four conversations, so the second run shows the fix works on that case. Four conversations cannot show how often the model misreads a message.

## One run, end to end

A recorded run from `data/synthetic/agent_runs/baseline/cand-002.json`. The candidate:

```json
{
  "target_specialty": "Pediatrics",
  "research_summary": "Community health work on childhood asthma and school-based programs; one year of pediatric clinic experience.",
  "visa_need": "H-1B"
}
```

The agent made two tool calls:

```
search_programs({"query": "Pediatrics", "visa": "H-1B", "specialty": "Pediatrics"})
get_program_publications({"program_id": "PRG-005"})
```

and returned one recommendation (from the saved run, unedited):

- **program_id:** `PRG-005`, **rank:** 1
- **source_ids:** `PRG-005`, `SYN-1007`
- **rationale:**
  > Harborview Children's Hospital accepts H-1B visas and lists research areas in pediatric asthma and school-based health programs (PRG-005). Additionally, publication SYN-1007 describes a school-based adherence program for childhood asthma, directly matching your background in community health work on childhood asthma and school-based programs.

The answer key accepts `PRG-005` and forbids `PRG-006` (J-1 only) and `PRG-007` (no visa sponsorship), so this run passes. The harness checks the program id and the source ids, not the prose.

## How it runs

Two animated walk-throughs of the same agent. Each step lights up the part that is working and moves a dot along the call; the caption says what happens.

**A. A local run:** the model picks a tool, the catalog answers, the run is capped and traced, the answer is checked in code, saved, and scored.

![Animated walk-through of one local run of the Program Fit Agent](docs/img/process-a-agent-run.svg)

**B. The same agent through the MCP server:** each tool call leaves the agent process, crosses stdio to a read-only server, and comes back with the same result text; Claude Code can call the same server.

![Animated walk-through of the agent calling the MCP server](docs/img/process-b-mcp.svg)

## How it fits together

```mermaid
flowchart TD
  subgraph data["data/synthetic (fictional)"]
    C["candidate profile"]
    P["programs and papers"]
    K["agent_cases.jsonl<br/>(answer key)"]
  end

  subgraph agent["agent/"]
    A["assistant (Gemini)"]
    T["tools: search_programs,<br/>get_program_publications"]
    F["final structured answer"]
    V["validation in code<br/>(program exists, visa fits,<br/>sources belong to it)"]
    A <--> T
    A --> F --> V
  end

  C --> A
  P --> T
  P --> M["mcp/<br/>read-only MCP server<br/>(same tools, stdio)"]
  M -.-> X["any MCP client"]
  V --> R["saved run (JSON)<br/>model + prompt version"]
  A -. "optional --trace" .-> L["Langfuse"]

  U["user messages"] --> H["chat/<br/>FastAPI service, Docker<br/>asks, then runs the agent"]
  H --> A
  H --> W["saved conversations (JSON)"]

  subgraph evals["evals/ (offline, no model)"]
    S["checks"]
  end

  R --> S
  W --> S
  K --> S
  S --> O["report + exit code"]
  O --> CI["GitHub Actions"]
```

Rules such as "the program must exist" and "the visa must fit" are enforced in code after the model answers, not left to the prompt. The agent's answer is a structured result (program id, rationale, source ids), so the harness scores it without parsing prose.

## What is here

| Folder | What it is |
|---|---|
| [`evals/`](evals/README.md) | Offline eval harness. Scores outreach drafts (is a cited paper made up?) and saved agent runs (is the first recommendation right, is a forbidden program recommended, how many tool calls?). No model is called. |
| [`agent/`](agent/README.md) | Program Fit Agent: LangGraph and Gemini, two tools over a synthetic catalog, answers validated in code, optional Langfuse tracing. |
| `data/synthetic/` | All data. 16 fictional programs, 22 fictional papers, 10 candidates with an answer key, 5 draft records, 90 recorded live agent runs (30 before the search limit, 30 after it, 30 with the tool calls going through the MCP server), and 4 scripted conversations with one recorded live run. |
| `openspec/` | The specs behind the code and the history of the changes, written before the code (OpenSpec). |
| [`learning/`](learning/README.md) | LangGraph email workflow from the Hugging Face Agents Course. Found and fixed a spam misclassification bug (7 of 15 runs → 0 of 15) by switching from free-text parsing to structured output, traced in Langfuse. Not the main project. |
| [`mcp/`](mcp/README.md) | Read-only MCP server (stdio) with the agent's two tools and the catalog as a resource, validated input and bounded output. Tested with an in-process client and run once with Claude Code. |
| [`review/`](review/README.md) | Supervisor graph (LangGraph) with two specialists: the Program Fit Agent and a reviewer that gives each sentence of a rationale a verdict (supported, partly, unsupported) with a quote, rules checked in code, scored on a hand-labeled claim key. |
| [`chat/`](chat/README.md) | Conversation service on the agent: a profile built over turns, fixed questions for a missing specialty or visa, the agent's recommendations with sources, follow-ups checked for made-up ids. FastAPI, in-memory sessions, JSON logs, Docker image, optional Langfuse tracing. |

## Try it live

A public demo of the chat service runs on Render's free plan: **<https://program-fit-chat.onrender.com>** (placeholder: the address is final once the service is deployed). Open it, describe yourself in a sentence, and the service asks for what is missing, recommends programs with their sources, and answers follow-ups. `/docs` has the API.

- All data is synthetic. The service sleeps when idle, so the first reply can take about a minute.
- The demo has limits so one visitor cannot use the whole model key: by default **20 turns per IP per day and 300 turns per day for everyone** (UTC days), answered with a `429` `demo_limit_reached`; the counters are in memory and restart when the service restarts or sleeps. Messages are limited to 2000 characters and sessions to 30 turns.
- To deploy your own copy: in Render choose **New > Blueprint**, pick your fork, and enter `GEMINI_API_KEY` when asked. `render.yaml` holds no key. Variables: [`chat/README.md`](chat/README.md#the-public-demo).

## Try it

Each project has its own environment (`uv`). Tests and CI never call a model and need no key.

```
cd evals && uv sync && uv run pytest
uv run python -m evals agent ../data/synthetic/agent_cases.jsonl ../data/synthetic/agent_runs/baseline

cd ../agent && uv sync && uv run pytest
cd ../mcp && uv sync && uv run pytest
cd ../chat && uv sync && uv run pytest
uv run python -m agent ../data/synthetic/candidates/cand-001.json        # live run: needs agent/.env (see .env.example)
```

## What CI does, and does not do

CI runs the tests of the four projects, scores the draft dataset, **replays a committed recorded run** of the agent (the first run made after the search limit) against the answer key, and replays the recorded chat conversations. It also builds the chat image, starts it without a key and calls `/health`. It exits with an error when a first recommendation is wrong, a forbidden program shows up, or the service did not ask for a missing field. It protects the scoring code, the answer key and the recorded run from edits that break them.

It does **not** run the agent: a prompt change that makes the live agent worse is not seen until someone runs the agent live, saves a new run and commits it. That keeps the API key and the cost out of CI. Each saved run records the model, a prompt version (a hash of the instruction text and the tool descriptions) and a code version (a hash of the parsed code of the graph, the tools, the catalog search, the validation, the prompt module and the answer models), so a recording made with different instructions or different code can be told apart. The 60 runs recorded before the code version existed have none.

## Known limits

- **Rationales are not checked claim by claim.** Ids are validated; whether a sentence is supported by its source is not.
- **Keyword search only.** Word forms match, synonyms do not ("cardiac" does not find "heart").
- **The stop is a fixed limit of 6 tool calls, plus a hint in the search message.** The model does not decide when it has searched enough; the limit is a safety net.
- **Chat follow-ups are checked for ids only.** A follow-up answer may not name a program or paper that does not exist or was not shown, but it can still say something wrong about a real one. The chat service has no authentication and keeps sessions in memory.
- **Synthetic data, small sample.** The results show how the agent behaves, not how good real recommendations would be.

## Status and next

Done: the harness for drafts and for agent runs, the agent, CI, recorded runs and a results table, Langfuse tracing, a search limit scored before and after, an MCP server with the agent's two tools, the agent run through that server and scored with the same answer key, a chat service with its own image, CI job and scored conversations.

Next: a claim-level check for rationales (probably an LLM judge).

## How it is built

- **Spec first.** Every part started as an [OpenSpec](https://github.com/Fission-AI/OpenSpec) change (proposal, requirements with scenarios, design, tasks) before code; the specs live in `openspec/specs/` and the archived changes in `openspec/changes/archive/`.
- **Synthetic data only.** No real candidates, faculty, emails or campaign data, and no production code from the product. Keys live in git-ignored `.env` files; `.env.example` lists the names.
- [`docs/PROGRESS.md`](docs/PROGRESS.md) is a dated log of what was done, what was found and what was left out on purpose.

## License

[MIT](LICENSE)
