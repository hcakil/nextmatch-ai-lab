## 1. Project setup

- [x] 1.1 Create `agent/` as its own uv project (package, test folder, `pyproject.toml`); confirm `pytest` runs from `agent/`. Dependencies are added only after approval.
- [x] 1.2 Add `agent/.env.example` (model name and key placeholders, no values) and a short `agent/README.md` stub (what it is, how to run, known limits to fill in later)

## 2. Catalog data and loader

- [x] 2.1 Write the pydantic models for program and publication (fields as in the `program-catalog` spec)
- [x] 2.2 Write the JSONL loaders with file, line and field errors, duplicate-id detection, and the check that every publication's `program_id` exists
- [x] 2.3 Tests: valid entry, missing field, wrong type, duplicate id, publication with unknown program id
- [x] 2.4 Write the synthetic catalog (about 15 to 20 fictional programs, several specialties, visa combinations and tiers, one specialty with no program) and its fictional publications; confirm both files load
- [x] 2.5 Check that the synthetic files contain no real institutions, people, publications or emails (read them once, record the check in the PR or commit message)

## 3. Search tools

- [x] 3.1 Implement keyword search over programs with specialty and visa filters; a program matches only if it shares a word with the query
- [x] 3.2 Tests: matching program ranked first, no match returns empty, visa filter, specialty filter, query with only unknown words
- [x] 3.3 Implement publication lookup by program id, with an explicit error for an unknown id, and its tests
- [x] 3.4 Wrap both as tools that return text containing the ids; test the returned text with a fixed catalog
- [x] 3.5 Match word forms in the keyword search with a small suffix-stripping step (for example "monitor" and "monitoring", "program" and "programs"), without a new dependency; add tests for matching forms and for words that must not be merged. Synonyms ("cardiac" and "heart") stay out of scope.

## 4. Output model and validation

- [ ] 4.1 Write the candidate input model (required and optional fields) and the recommendation result model (program id, rank, rationale, source ids, empty-list reason, tool trace)
- [ ] 4.2 Implement the validation step: unknown program, visa mismatch, source not linked to the program, rank rebuild
- [ ] 4.3 Tests for each rejection case and for a fully valid result, with no model involved

## 5. Agent graph

- [ ] 5.1 Build the LangGraph loop (assistant node, tool node, `tools_condition`) with the model passed in as a parameter; read the key and model name from the environment and stop with a clear error if the key is missing
- [ ] 5.2 Write the system prompt (search first, cite ids only, honour the visa need, say so when nothing matches)
- [ ] 5.3 Produce the final answer through structured output, run the validation step, and attach the tool trace from the message history
- [ ] 5.4 Tests with a scripted fake model: tool calls are traced, an invalid final answer is rejected, an unknown program is dropped, a no-match specialty gives an empty list with a reason

## 6. Run and document

- [ ] 6.1 Add a command-line entry point (`python -m agent`) that reads a synthetic candidate JSON file and prints the result; run it once live on a few synthetic candidates (manual, needs the key)
- [ ] 6.2 Add two or three synthetic candidate files under `data/synthetic/` (including one with a specialty that has no program)
- [ ] 6.3 Fill in `agent/README.md`: what it does, how to run, the output shape, known limits (model may skip search, rationale text is not claim-checked, keyword search only)
- [ ] 6.4 Record the live-run observations (tool use, any skipped search, any ungrounded content) in `docs/PROGRESS.md` as input for the scoring change
