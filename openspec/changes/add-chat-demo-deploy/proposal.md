## Why

The chat service runs locally and in a container, but nobody can try it without cloning the repository and holding a Gemini key. A public demo lets a reader talk to the agent in a browser. A public endpoint that spends a paid model key needs guardrails first: without limits one visitor, or one script, can use the whole key.

## What Changes

- Add demo guardrails to the chat service: a per-IP limit and a global limit of turns per day, both set by environment variables, answered with a clear `429` in the existing error format; CORS restricted to origins listed in an environment variable.
- Serve a single-file chat web page at `/` (plain HTML and JavaScript, no framework, no build step). The page keeps a session id in the browser, shows replies with program ids and cited source ids, and says that all data is synthetic and the service sleeps when idle. `/docs` (Swagger) is turned on.
- Add `render.yaml`, a Render blueprint that builds `chat/Dockerfile` on the free plan. The Gemini key is set in the Render dashboard, never in the repository.
- README section "Try it live": the URL, how to deploy, the limits.
- After the owner deploys, run the four scripted conversations once against the public URL and record the result.

## Capabilities

### New Capabilities
- `chat-demo`: the demo limits, the CORS rule, the web page and the API docs page.

### Modified Capabilities
- `chat-packaging`: adds the Render blueprint requirement. Existing requirements are unchanged.

## Non-goals

- Authentication, accounts, payment, or a database: counters are in memory and reset when the service restarts or sleeps (a stated limit of the demo).
- More than one process or instance.
- A custom domain, a CDN, or any hosting other than Render.
- Changing the conversation logic, the agent, or the existing endpoints.
- Real data of any kind.

## Impact

- `chat/`: new `limits` module, a static page, changes in `app.py` and `__main__.py`, new tests. No new dependency: CORS and static serving come with FastAPI/Starlette.
- New top-level file `render.yaml` (outside the published list in `CLAUDE.md`; added to it, since the owner asked for it).
- `README.md`, `chat/README.md`, `CLAUDE.md` (published list), `docs/PROGRESS.md`.
