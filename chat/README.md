# chat

A small conversation service on top of the Program Fit Agent. A candidate describes themselves in free text; the service asks for a missing specialty or visa need, runs the existing agent, answers with recommendations that cite their sources, and then answers follow-up questions from the conversation. It is served over a REST API (FastAPI) and packaged as a Docker image. All data is synthetic.

The conversation is written in code around the agent, not in a prompt. The agent (`agent/`, unchanged) is reused through a path dependency: its graph, tools and validation run as they are. The model reads each message into a profile; the code decides what happens next.

## How a turn works

```
message -> model reads it into profile updates      (the only job of the model here)
        -> code merges the updates into the profile
        -> something missing (specialty, visa)?     yes: a fixed question, status needs_info
        -> no recommendation yet, or the specialty, visa or state changed?
                                                    yes: run the agent, reply built from its validated result
        -> otherwise: a follow-up, answered by the model with the history and tools,
           then every program and publication id in the answer is checked in code
```

- **Visa has three states:** not yet stated, none, or a type. "Not yet stated" is never read as "none", so the service asks.
- **Recommendation replies are built from the agent's validated result**, not written by the model. A recommendation the agent's validation rejected is not shown.
- **Follow-ups** may use the agent's two tools and one extra read-only tool, `list_programs_by_state` (two-letter code), because the catalog search matches words in specialty and research areas and never a state. The number of tool calls is the agent's limit (6).
- **Id check.** A follow-up reply may only name program and publication ids that exist in the catalog and were shown to the user or returned by a tool in this session. Otherwise the user gets a fixed reply that says the answer could not be checked, and the ids are logged.

## API

`POST /chat` takes a session id and a message. A new session id starts a session.

```
curl -s localhost:8000/chat -H 'content-type: application/json' -d '{
  "session_id": "demo-0001",
  "message": "Hello, I am applying for Internal Medicine. I have two years of clinical research on heart failure outcomes and remote patient monitoring."
}'
```

```json
{"session_id": "demo-0001",
 "reply": "Do you need visa sponsorship? If so, which visa type (for example J-1 or H-1B)?",
 "status": "needs_info", "missing": ["visa"], "recommendations": [], "tool_calls": [], "turn": 1}
```

`status` is `needs_info`, `recommendations` or `answer`. Recommendations carry a program id, rank, rationale and source ids.

`GET /health` returns `{"status": "ok", "model_configured": false}`. It makes no model call; it only says whether a Gemini key is set.

Rules: the session id is 8 to 64 characters of letters, digits, `-` and `_`; the message is 1 to 2000 characters and not only spaces. Every error has one shape, `{"error": {"code", "message"}}`, with no stack trace and no key:

| Status | Code | When |
|---|---|---|
| 422 | `validation_error` | a bad session id or message (the message names the field, never the input) |
| 429 | `session_full` | the session has had 30 turns |
| 502 | `invalid_model_output` | the model's answer did not fit the expected form |
| 503 | `model_unavailable` | no key, or the model service cannot be reached |
| 500 | `internal_error` | anything else; the details go to the log only |

Sessions are kept in memory: at most 1000 (the least recently used is dropped), 30 turns each, dropped after 60 minutes without use. Two requests for one session run one after the other.

## Run it

```
cd chat && uv sync
uv run pytest                                   # no key, no network, no model
GEMINI_API_KEY=... uv run python -m chat        # or put the key in agent/.env; listens on 127.0.0.1:8000
```

With Docker, from the repository root (the image needs `agent/` and `data/synthetic/`):

```
docker build -f chat/Dockerfile -t program-fit-chat .
docker run --rm -p 8000:8000 -e GEMINI_API_KEY=... program-fit-chat
```

The image has no key and no `.env` file: `.dockerignore` lists what may go in (an allowlist), and the key is given when the container starts. It runs as a non-root user with one worker, because the sessions live in that process's memory.

Logs: one JSON line per request on stderr, with the session id, the number of completed turns, the outcome (the status or the error code), the latency, the names of the tools called, the number of rejected recommendations and any ids that failed the check. They never hold the text of a message or a reply. Tracing is off by default; `CHAT_TRACE=1` sends each turn of the agent and the follow-ups to Langfuse (keys as for `agent/`), with the session id as the Langfuse session. With it off, the Langfuse library is not loaded.

## The public demo

`GET /` serves a one-file chat page (plain HTML and JavaScript, no framework, no build step; replies are inserted as text, and the page carries a Content-Security-Policy). `/docs` is the API documentation. `render.yaml` is a Render blueprint that builds `chat/Dockerfile` on the free plan.

| Variable | Default | Meaning |
|---|---|---|
| `GEMINI_API_KEY` | none | The model key. Enter it in the Render dashboard; it is never in the repository. |
| `CHAT_LIMIT_PER_IP_DAY` | 20 | Turns per client IP per UTC day. `0` turns the limit off. |
| `CHAT_LIMIT_PER_DAY` | 300 | Turns per UTC day for everyone. `0` turns the limit off. |
| `CHAT_TRUSTED_PROXY_HOPS` | 1 | How many proxies in front of the service add an address to `X-Forwarded-For`. The client address is read that many entries from the right, so a caller cannot choose its own counted address. `0` ignores the header. |
| `CHAT_CORS_ORIGINS` | none | Comma-separated origins allowed to call the API from another website. Unset: no CORS headers (the built-in page is same-origin). |

To play the four scripted conversations against a running service (for example the public demo) instead of in process, add `--url https://...` to `python -m chat.run_cases`: no model key is needed on your side, and the saved transcripts name the service as the model. The four conversations take 8 turns, so with the default limit of 20 per IP per day they can be played twice a day at most.

A turn counts when the request passed validation, before the model is called, so a failed model call still counts. When a limit is reached the answer is `429` with code `demo_limit_reached`, a message saying which limit and when it restarts, and a `Retry-After` header. IP addresses are counters in memory and are never logged. The counters restart when the service restarts or sleeps (Render's free plan sleeps after about 15 minutes idle), so the daily cap is a best effort: the key's own quota in Google AI Studio is the last line of defense.

**Review of recommendations (optional).** With `CHAT_REVIEW=1` the service runs the reviewer from `review/` on each recommendation turn and adds a line to the reply for every sentence that is not supported, plus a `review` field in the response with the verdict and the reviewer's reason. The recommendations themselves are unchanged. If the reviewer fails the turn still succeeds (the failure is logged by its type only). It is off by default and off on the public demo: it flagged about one in five true sentences in `review/README.md`, which is too noisy to show to every visitor.

## What was checked

- **Tests** (`uv run pytest`, 168 tests, no network, no key, no model): the profile and its merge rules, every turn type with a scripted model and the real catalog, follow-ups and the id check, every status code and error shape, the limits of the session store with an injected clock, the logs (no message text in any line), tracing on and off. The scripted model means these tests check the code, not what Gemini does with a message.
- **Four scripted conversations, one live run.** `data/synthetic/chat_cases.jsonl` holds four conversations, each tied to a candidate of the agent's answer key: the visa left out, the specialty left out, everything in the first message and then "any program in Ohio?", and a visa-sensitive candidate whose best research match takes no visa. `python -m chat.run_cases` plays them against the live model and saves a transcript each (`data/synthetic/chat_runs/`); `python -m evals chat` scores the transcripts with no model call, and CI replays them.
  - Scored checks, blocking: the service asks for exactly the missing field and recommends nothing on that turn; the first choice of the last recommending turn is acceptable; no turn names a forbidden program. Reported only: every turn has the expected status; a follow-up reply is not empty and not the "could not be checked" reply.
  - Result (2026-12-24, `gemini-2.5-flash`, 4 conversations, 13 tool calls): all five checks passed in all four conversations.
  - **The first live run did not pass everything, and the fix was made after seeing it.** In the Ohio conversation the model read "Is there any program in Ohio?" as the candidate's preferred state, so the service ran the agent again and recommended a neurology program again instead of listing Ohio programs. The reading instruction was changed (a question about programs in a state is not a preference), and the second run, saved here, used `list_programs_by_state` and answered. The instruction was tuned on the same four conversations, so the second run shows that this fix works on that case, not that the service reads messages correctly in general.
  - Four conversations cannot show how often the model misreads a message. They show that the behavior is possible and the scoring works; a rate would need many conversations.
- **The image.** Docker is not installed on the machine where this was written. The image's steps were reproduced by hand in a clean folder with the same layout (locked install without test tools, Python 3.12, no `.env`): the service started and `/health` answered. The first real build is the CI job `chat`, which builds the image, starts it without a key and calls `/health`.
- **Tracing** was tested with a stand-in handler (the configuration, the session id, the flush), not sent to Langfuse from this service.

## Security and limits

- **Not for production.** No authentication: a session id is chosen by the caller and is not a secret, so anyone who knows it can continue that session. Do not use personal data as a session id: it is written to the logs. One process, in-memory sessions, no streaming. Rate limits exist only as the demo limits above (in memory, per UTC day).
- **User text goes to Gemini.** Every message is sent to the model provider. This repository uses synthetic text only; a real deployment would need a decision about that.
- **The id check only checks ids.** A follow-up reply can still say something wrong about a real program, for example about a visa, and it passes. Recommendation turns carry the strong guarantees (the agent's validation); follow-ups carry the weak one.
- **A missing research summary** is passed to the agent as "Not stated by the candidate." and does not block a recommendation. A new summary alone does not trigger a new recommendation; a changed specialty, visa need or preferred state does.
- **Fixed questions.** They are the same words every time, so they can be asserted in tests, and they sound stiff.
- **Keyword search.** The agent's search matches words, not meaning ("cardiac" does not find "heart"), and so does the follow-up search.
- **The model's "unreachable" errors are mapped to 503 except inside the agent**, whose final-answer step reports any failure as invalid output (502). That step is in `agent/`, which this project does not change.
