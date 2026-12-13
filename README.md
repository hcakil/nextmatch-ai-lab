# nextmatch-ai-lab

[![CI](https://github.com/hcakil/nextmatch-ai-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/hcakil/nextmatch-ai-lab/actions/workflows/ci.yml)

An eval harness and a tool-using agent for matching international medical graduates with residency programs, built on concepts from a real product (NextMatchAI) with **synthetic data only**.

The question behind it: *when an LLM recommends a program or writes an outreach email, how do you know it is right, and how do you notice when a change makes it worse?* This repository answers it with rule-based checks that run offline, a recorded set of agent runs, and a CI job that fails when the answer is wrong.

**In short**

- A LangGraph agent recommends residency programs using two tools over a synthetic catalog. The hard rules (the program exists, the visa fits, the cited sources belong to the program) are checked in code after the model answers, not left to the prompt.
- Ten synthetic candidates, three live runs: the first recommendation was acceptable and no forbidden program was recommended in **30 of 30** runs. One traced run took about 3.6 s and 6k tokens, roughly $0.002.
- The evals found a real failure: when no program matches, the agent gives the right answer but keeps searching, up to 17 tool calls against a budget of 6. Reading the runs found a sentence with wrong reasoning that every check passed (see [Results](#results)).
- CI replays the recorded runs against an answer key, with no model call and no API key.

## Results

**Draft harness** (`evals/`): the 5 synthetic outreach records pass (`5 of 5 records fully passing; grounding failures: 0`). A draft that cites a paper not in its record fails the build: `rec-003-fabricated  grounding:FAIL (cited publication not in record: "Okafor et al., 2019")`, exit code 1.

**Program Fit Agent** (`agent/`): Ten synthetic candidates (normal matches, a visa trap, a near-miss research match, specialties with no program, a synonym case), scored against an answer key. Three live runs on 2026-12-13, `gemini-2.5-flash`, prompt version `5d2c1a66`. Counts are runs that passed, out of ten candidates.

| Check | Run 1 | Run 2 | Run 3 | Fails the build |
|---|---|---|---|---|
| First recommendation is acceptable | 10 | 10 | 10 | yes |
| No forbidden program recommended | 10 | 10 | 10 | yes |
| Nothing rejected by the agent's own validation | 10 | 10 | 10 | no |
| Searched before answering | 10 | 10 | 10 | no |
| At most 6 tool calls | 8 | 8 | 8 | no |

![Langfuse trace of one agent run](docs/img/langfuse-trace.png)

*One `--trace` run on a no-match candidate: five tool calls and seven model calls in a single trace.*

What this says, and what it does not:

- The first choice and the traps (a visa no program accepts, a tier 1 program that is the wrong match, a neighboring specialty) were right in all 30 runs.
- The two failures are always the same candidates, the specialties with **no program**: the agent answers correctly ("none") but keeps searching, 17, 8 and 8 times for dermatology against a budget of 6. It does not know when to stop.
- Only the first recommendation is scored, and rationales are **not** checked claim by claim. In one recorded run (`cand-009`, a candidate who needs no visa) the agent picked the right program and passed every check, but wrote: *"It accepts J-1 visas, which fits your lack of visa needs."* The answer is right; the reasoning is not. A claim-level check is the next step.
- Ten candidates and three runs are a small sample. These are counts, not rates.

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

```json
{
  "program_id": "PRG-005",
  "rank": 1,
  "rationale": "Harborview Children's Hospital accepts H-1B visas and lists research areas in pediatric asthma and school-based health programs (PRG-005). Additionally, publication SYN-1007 describes a school-based adherence program for childhood asthma, directly matching your background in community health work on childhood asthma and school-based programs.",
  "source_ids": ["PRG-005", "SYN-1007"]
}
```

The answer key accepts `PRG-005` and forbids `PRG-006` (J-1 only) and `PRG-007` (no visa sponsorship), so this run passes. The harness checks the program id and the source ids, not the prose.

## How it fits together

```mermaid
flowchart LR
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
  V --> R["saved run (JSON)<br/>model + prompt version"]
  A -. "optional --trace" .-> L["Langfuse"]

  subgraph evals["evals/ (offline, no model)"]
    S["5 checks"]
  end

  R --> S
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
| `data/synthetic/` | All data. 16 fictional programs, 22 fictional papers, 10 candidates with an answer key, 5 draft records, and 30 recorded live agent runs. |
| `openspec/` | The specs behind the code (8 capabilities) and the history of 4 changes, written before the code (OpenSpec). |
| [`learning/`](learning/README.md) | LangGraph email workflow from the Hugging Face Agents Course. Found and fixed a spam misclassification bug (7 of 15 runs → 0 of 15) by switching from free-text parsing to structured output, traced in Langfuse. Not the main project. |
| `mcp/` | An MCP server exposing the agent's tools. **Not started yet** (see Status). |

## Try it

Each project has its own environment (`uv`). Tests and CI never call a model and need no key.

```
cd evals && uv sync && uv run pytest
uv run python -m evals agent ../data/synthetic/agent_cases.jsonl ../data/synthetic/agent_runs/baseline

cd ../agent && uv sync && uv run pytest
uv run python -m agent ../data/synthetic/candidates/cand-001.json        # live run: needs agent/.env (see .env.example)
```

## What CI does, and does not do

CI runs the tests of both projects, scores the draft dataset, and **replays a committed recorded run** of the agent against the answer key. It exits with an error when a first recommendation is wrong or a forbidden program shows up. It protects the scoring code, the answer key and the recorded run from edits that break them.

It does **not** run the agent: a prompt change that makes the live agent worse is not seen until someone runs the agent live, saves a new run and commits it. That keeps the API key and the cost out of CI. Each saved run records the model and a hash of the prompt text, so a stale recording can be spotted.

## Known limits

- **Rationales are not checked claim by claim.** Ids are validated; whether a sentence is supported by its source is not.
- **Keyword search only.** Word forms match, synonyms do not ("cardiac" does not find "heart").
- **No stopping rule on a no-match** (see Results).
- **Synthetic data, small sample.** The results show how the agent behaves, not how good real recommendations would be.

## Status and next

Done: the harness for drafts and for agent runs, the agent, CI, recorded runs and a results table, Langfuse tracing.

Next: a claim-level check for rationales (probably an LLM judge), a stopping rule for the no-match case (scored before and after), and an **MCP server** that exposes the agent's two tools to other clients.

## How it is built

- **Spec first.** Every part started as an [OpenSpec](https://github.com/Fission-AI/OpenSpec) change (proposal, requirements with scenarios, design, tasks) before code; the specs live in `openspec/specs/` and the archived changes in `openspec/changes/archive/`.
- **Synthetic data only.** No real candidates, faculty, emails or campaign data, and no production code from the product. Keys live in git-ignored `.env` files; `.env.example` lists the names.
- [`docs/PROGRESS.md`](docs/PROGRESS.md) is a dated log of what was done, what was found and what was left out on purpose.

## License

[MIT](LICENSE)
