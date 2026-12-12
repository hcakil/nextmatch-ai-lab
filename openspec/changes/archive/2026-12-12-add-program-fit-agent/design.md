## Context

See proposal.md for motivation. `agent/` is empty. The repo is public and all data is synthetic. `evals/` is a separate uv project with its own pydantic models (candidate, faculty, publication). The learning exercises (`learning/hf-agents-course/`) already show the pattern this agent follows: a LangGraph loop with an assistant node and a tool node, Gemini through `langchain-google-genai`, and a keyword retriever. Two lessons from those exercises shape this design: the course BM25 retriever returns zero-score documents (so "no match" never happens), and the model sometimes skips a tool and fills the answer from its own knowledge (so recommendations must be validated in code, not trusted).

## Goals / Non-Goals

**Goals:**
- The agent's output is a checked data structure, not free text, so the eval harness can score it later without parsing prose.
- Everything except the model call is deterministic and testable offline.
- Rules that must always hold (program exists, visa fits, sources belong to the program) are enforced in code after the model answers.

**Non-Goals:**
- A plugin system for tools, a config file, or a UI.
- Making the model better at ranking. v1 shows what the agent does; improving it is measured by the next change.

## Decisions

**Own uv project in `agent/`, own models.** It mirrors `evals/` (its own `pyproject.toml`, tests, README). The catalog and publication models are defined in `agent/` and not imported from `evals/`. Alternative: share models between the two projects; rejected for v1 because it couples two projects before the scoring change shows which fields the harness needs. Duplication is small and can be merged later.

**Data in two JSONL files.** `data/synthetic/programs.jsonl` and `data/synthetic/program_publications.jsonl`, loaded with line-numbered, field-named errors, as in the harness. Publications carry a `program_id`; the loader checks that it exists. Target size: about 15 to 20 programs with 1 to 3 publications each, covering several specialties, visa combinations and tiers, including a specialty with no program (to test the no-match case).

**Keyword search with `rank-bm25` directly, zero scores dropped.** BM25 needs no embeddings and no API key, so tests and CI stay free and deterministic. A program matches only when it shares at least one word with the query, and BM25 only orders the matches; this fixes the gap found in the course code (zero-score results returned). Matching is decided by word overlap, not by the BM25 score, because BM25 gives a word found in exactly half of the documents a weight of zero and would drop a real match. The index is built over the whole catalog and the filters are applied to the ranked results, because an index over a filtered subset skews the weights. Specialty and visa are exact filters applied before ranking. Alternatives: `langchain-community`'s `BM25Retriever` (being sunset, and it returns zero-score results); embeddings (cost, nondeterminism, and not needed for 15 to 20 programs).

**Two plain-function tools.** `search_programs(query, specialty=None, visa=None)` and `get_program_publications(program_id)`. Arguments are explicit so the model fills them in and the trace is readable. Tools return text with the ids included, because the model must be able to cite ids. Alternative: one combined tool; rejected because the agent should decide when it needs publications at all.

**LangGraph loop with Gemini.** Same graph shape as Unit 2 and 3 (assistant node, tool node, `tools_condition` loop), model through `langchain-google-genai`, key and model name from the environment. The repo's `openspec/config.yaml` context says "Gemini via LiteLLM"; that line is stale for this code path, because everything built so far uses `langchain-google-genai`. Alternative: LiteLLM behind the same graph; deferred, see Open Questions.

**Final answer through structured output, then validated in code.** After the tool loop, the final answer is produced with `with_structured_output` against the recommendation model. A separate, pure validation step then removes or rejects: unknown program ids, programs whose visa types do not include the candidate's need, and source ids that are not the program's own id or one of its publications. Rank numbers are rebuilt without gaps after removal. Alternative: ask the prompt to follow the rules; rejected because the Unit 3 runs showed the model adds unretrieved content even when told otherwise. The prompt still states the rules, so the model usually complies, and the code guarantees it.

**Trace from the message history.** The ordered tool calls (name and arguments) are read from the graph's message list after the run and attached to the result. No extra tracing service is required; Langfuse can be added later without changing the result shape.

**Tests use a fake model.** The graph takes the model as a parameter, so tests pass a scripted fake that returns fixed tool calls and a fixed final answer. Live Gemini runs are manual (`python -m agent`), never part of pytest.

## Risks / Trade-offs

- [The model skips the search tool and recommends from its own knowledge] → The code-level check rejects ids that are not in the catalog; the prompt requires searching first; the trace shows when it did not. A model that picks a catalog program without searching still passes validation, which is a known limit that the later eval should measure.
- [A rationale cites a real source id but says something the abstract does not support] → Not detected in v1 (the same gap as the harness's grounding check). Claim-level checking is a later change.
- [BM25 misses a good program because words differ ("cardiac" vs "heart")] → Accepted for v1; synthetic descriptions use consistent vocabulary, and embeddings can replace the search behind the same tool later.
- [Synthetic catalog is too clean to show real differences between models] → Include near-miss cases (right specialty but wrong visa, right visa but weak research match) when writing the catalog.
- [A live run costs money and needs a key] → Live runs are manual and use a small, cheap model; the key stays in `.env`, which is git-ignored.

## Open Questions

- Whether CI later replays saved agent outputs or runs the agent live. This belongs to the scoring change (Week 4) and does not affect the specs or tasks here.
- Whether to move the model call behind LiteLLM for provider independence, once there is a reason to compare providers.
