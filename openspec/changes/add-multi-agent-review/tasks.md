## 1. Reviewer

- [ ] 1.1 `review/` as a uv project (path dependency on `agent/`, no new third-party dependency); models, sentence splitting, evidence text; tests
- [ ] 1.2 The reviewer: prompt, structured output, the rules in code; tests with a scripted model (one verdict per sentence, invented quote, no quote, missing sentence, flagged)
- [ ] 1.3 The supervisor graph; tests (same recommendations, review per recommendation, no review when no match, routing in code)

## 2. Key and scoring

- [ ] 2.1 `claim_cases.jsonl` (saved-run rationales and constructed faults, every sentence labeled) and its loader; tests
- [ ] 2.2 `python -m review` commands to run the supervisor on candidates and the reviewer on the key, saving runs; tests
- [ ] 2.3 `evals review` command and checks; tests

## 3. Live runs

- [ ] 3.1 Three live supervised runs and three live claim runs, saved; score with `evals agent` and `evals review`; scan for keys

## 4. Chat and packaging

- [ ] 4.1 `CHAT_REVIEW=1` in the chat service (flag, note, field, failure handling); Dockerfile, `.dockerignore`, CI; tests
- [ ] 4.2 CI job `review` and the two replays; READMEs, `CLAUDE.md`; `openspec validate --strict`; sync and archive
