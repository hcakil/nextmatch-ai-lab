# Week 6 — plan (starts after the public demo is live)

Goal: close what the last weeks left open, measure the reviewer better, and finish the learning items that moved here.
Total time: ~14–16 hours. Real progress is tracked in `PROGRESS.md`.

Prerequisites: the chat service, the demo guardrails and the reviewer (`review/`) are built; `add-chat-service` and `add-multi-agent-review` are archived; `add-chat-demo-deploy` stays open until the demo has been deployed on Render and checked (task 3.3). CI has jobs `evals`, `agent`, `mcp`, `review` and `chat`.

## What the last weeks left (input for this week)
- The reviewer flags the `cand-009` visa sentence every time on the key, and also about one in five true sentences. The key is small (50 sentences, 23 rationales) and written by the person who built the checker; the prompt was written after the `cand-009` example was known.
- The supervised live runs did not contain the "fits your lack of visa needs" sentence, so that error is measured only on the fixed key.
- The public demo's counters are in memory and restart when the service sleeps; `CHAT_TRUSTED_PROXY_HOPS` has to be checked on Render.

## Reviewer
- [ ] Look at the false alarms of the three claim runs one by one and sort them: a wrong label in the key, a reviewer error, or a real ambiguity. Fix labels only with a note in the key, never the prompt in the same step.
- [ ] Grow the key with rationales from new live agent runs that nobody has labeled before (a held-out part), so the prompt is not judged on the sentences it was written for.
- [ ] Decide with the held-out numbers whether `CHAT_REVIEW` can be turned on in the public demo.

## Public demo
- [ ] After the Render deploy: check `/health`, the page, the 429 after the limit, and that a forged `X-Forwarded-For` does not change the counted address; set `CHAT_TRUSTED_PROXY_HOPS` if it differs from 1.
- [ ] Run the four scripted conversations against the public URL (`python -m chat.run_cases ... --url`) and record the result next to the local one.
- [ ] Archive `add-chat-demo-deploy`.

## CI and repository
- [ ] Bump the actions that GitHub warns about (Node.js 20): `actions/checkout`, `astral-sh/setup-uv`, `actions/upload-artifact`, after confirming the new versions.
- [ ] Follow-up answers in chat are checked for ids only; decide whether the reviewer idea applies to them (its own spec).

## Learning (moved from Week 5)
- [ ] Hugging Face Unit 4 (final challenge; the completion certificate needs a benchmark score of at least 30%, per the course's Unit 0 page)
- [ ] DeepLearning.AI Agentic AI (Andrew Ng): confirm first that it is free to audit and how long it is
- [ ] Flutter integration (production side, not in this repository): only the interface (the result's JSON fields) may be written down in `docs/`, never production code or real data

## How we work
- Review mode and spec-first, as in `CLAUDE.md`. Commit after each task group; messages in English, without attribution trailers. A push needs the owner's OK, because the repository is public.
