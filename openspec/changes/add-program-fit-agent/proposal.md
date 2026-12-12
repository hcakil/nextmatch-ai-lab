## Why

Program recommendations in the production product are rule-based (tier and visa filters). They cannot explain why a program fits a candidate's research background, and they cannot use what a program's faculty has published. A tool-using agent can match a candidate profile to programs and give a rationale that cites its sources. Building it in the public repo, on synthetic data, is the second piece of evidence (after the eval harness) that the repo is meant to show: an agent whose output can be checked, not only read.

## What Changes

- Add a synthetic program catalog under `data/synthetic/` (fictional programs with institution, specialty, accepted visa types, tier, location, and research areas) and a fictional publication set linked to those programs.
- Add a Python agent under `agent/` that takes a synthetic candidate profile and returns a ranked list of programs, each with a rationale and the ids of the sources behind it.
- Give the agent two tools: catalog search (keyword search that returns only matching programs) and publication search (publications linked to a program).
- Make the agent output a validated, structured result (pydantic), so each recommendation names a program id and source ids that another program, such as the eval harness, can check.
- Keep the agent runnable without a network search tool; it only reads the repo's synthetic data. A Gemini API key is needed to run it live.
- Add pytest coverage for the catalog loader, the search tools and the output model, without any LLM call.

## Capabilities

### New Capabilities
- `program-catalog`: the synthetic program and publication data format, its loading and validation, and the keyword search over it.
- `program-fit-agent`: the candidate input, the tool-using agent behavior, and the structured, source-cited ranked output.

### Modified Capabilities
<!-- None. The existing eval specs are not changed here; scoring agent output is a later change. -->

## Non-goals

- Scoring the agent's output with the eval harness, and any CI step for it (the next change, planned for Week 4).
- A CV parsing tool (a later change; v1 takes a structured candidate profile).
- Embedding or vector search (v1 uses keyword search; embeddings can replace it later behind the same tool).
- Conversation memory, multi-turn refinement, or a UI.
- Web search or any live data source.
- The MCP server and the Flutter integration.
- Any real candidate, program, faculty member, email, or production code. All data is synthetic.

## Impact

- New code: `agent/` (Python package and tests, own uv project like `evals/`).
- New data: `data/synthetic/programs.jsonl` and a publications file, synthetic only.
- Dependencies (to be approved before adding): `langgraph`, `langchain-google-genai`, `rank-bm25`, `pydantic`, `pytest`, `python-dotenv`. All except the project's own pins are already used in `learning/`.
- No effect on `evals/` or on the production NextMatchAI apps.
