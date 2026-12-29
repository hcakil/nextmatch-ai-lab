## Why

The page at `/` is a plain test form. It is the first thing a visitor sees, so it should present the product: what it does, who it is for, a chat that is easy to start, and how it works. The wording "demo" and "synthetic" in the visible interface undersells the work and distracts from it.

## What Changes

- Replace the page at `/` with a single-page product site for "Program Fit AI Assistant": short hero, chat panel as the main element with suggested example prompts, a "How it works" section with the two existing diagrams, and links to GitHub.
- Remove the words "demo" and "synthetic" from everything a visitor sees; keep one small footer line "Example data for illustration".
- Show a friendly "waking up" state when the first reply is slow, instead of a fixed warning.
- Serve the two existing diagrams (`docs/img/process-a-agent-run.svg`, `docs/img/process-b-mcp.svg`) from the service at `/img/<name>`; the Docker image copies them.
- Keep: no framework, no build step, no external script, font, image or tracker; replies inserted as text; Content-Security-Policy header; `/docs`; the API and its limits do not change.

## Capabilities

### New Capabilities
- `chat-site`: the product page served at `/`, the diagram route, and the waking-up state.

### Modified Capabilities
- `chat-packaging`: the image also carries the two diagrams.

## Impact

- `chat/src/chat/static/index.html` (rewritten), `chat/src/chat/app.py` (diagram route, CSP gains `img-src 'self'`), `chat/Dockerfile`, `.dockerignore`, `chat/tests/test_app.py`, README wording.
- The "Chat web page" requirement in the still-open change `add-chat-demo-deploy` is superseded by `chat-site`; it is dropped from that change's delta before that change is archived.
- No new dependency. Render redeploys from `main` on push.
