## 1. Project

- [x] 1.1 Create `chat/` as its own uv project with a path dependency on `agent/` (ask before adding `fastapi` and `uvicorn`, and a test-client dependency if needed); `uv sync --locked` works; update `CLAUDE.md` folder lists after approval

## 2. Conversation logic (no HTTP, no real model)

- [x] 2.1 The profile with the three visa states, the merge of updates, the missing-field decision and the fixed questions; tests without a model
- [x] 2.2 The turn step: read the message into updates with a scripted model, ask, run the agent when complete and when a stated part changed, build the reply from the validated result; tests with a scripted model and the real catalog (ask for the visa, ask for both, recommend, nothing fits, no repeat, rerun after a change, two sessions kept apart)
- [ ] 2.3 Follow-ups: the state tool, the bounded follow-up loop, the id check with the fixed fallback reply; tests (why this one, a program in Ohio, an invented id replaced, tool-call limit)

## 3. HTTP service

- [ ] 3.1 `POST /chat` and `GET /health`, input validation, the single error format and its handlers, the session store with its limits and per-session lock; tests with the framework's test client (every status code, turn cap, store full, idle drop with an injected clock, no key gives 503, health without a key)
- [ ] 3.2 Structured request logs and optional tracing; tests (one log line with the fields and no message text; tracing off needs no credentials)

## 4. Evaluation

- [ ] 4.1 `chat_cases.jsonl` (four cases), the conversation runner that saves transcripts, and tests of both
- [ ] 4.2 The `evals` command and checks for transcripts (ask check, expected program, forbidden programs, follow-up report), tests, exit codes
- [ ] 4.3 Save one live run of the four conversations (live Gemini, key never printed); score it; check the transcripts for keys and personal data

## 5. Packaging and CI

- [ ] 5.1 `chat/Dockerfile`, `.dockerignore`, run instructions; the `chat` CI job (tests, image build, health smoke test without a key) and the transcript replay in the `evals` job
- [ ] 5.2 `chat/README.md` (what it does, the API with an example request, run locally and in Docker, security and limits, results of the live run), root README, `docs/PROGRESS.md`
- [ ] 5.3 `openspec validate add-chat-service --strict`; sync the four specs and archive the change after review
