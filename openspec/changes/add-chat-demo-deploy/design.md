## Context

The service is one process with in-memory sessions. Render's free plan runs one instance that sleeps after about 15 minutes without traffic and restarts on deploy, so any counter in memory resets then. That is acceptable for a demo; the Gemini key's own quota in Google AI Studio is the last line of defense, and the README says so.

## Decisions

- **Limits live in `chat/src/chat/limits.py`**, a small class with an injected clock. A day is a UTC calendar day. `check(ip)` counts one turn for the IP and for the service, or raises `DemoLimitReached` without counting. Defaults when started with `python -m chat`: 20 turns per IP per day (`CHAT_LIMIT_PER_IP_DAY`), 300 per day (`CHAT_LIMIT_PER_DAY`); `0` turns a limit off. `create_app` takes `limits=None`, which means no limits, so tests and library use are unchanged.
- **What counts:** every `POST /chat` that passed input validation, checked before the model is called, so a failed model call still counts. A rejected request (422) does not.
- **Error:** `429` with code `demo_limit_reached`, a message that says which limit (yours, or the whole demo) and when it resets, and a `Retry-After` header with the seconds to the next UTC midnight. The format is the existing `{"error": {"code", "message"}}`.
- **Client IP:** behind Render's proxy the socket address is the proxy's. The IP is taken from `X-Forwarded-For`, counting `CHAT_TRUSTED_PROXY_HOPS` entries from the right (default 1: the entry the nearest trusted proxy added). `0` ignores the header. If the header has fewer entries than that, the socket address is used. A caller cannot choose its own counted IP by sending a header, because only entries added by trusted proxies are read. IPs are kept in memory as counter keys only, never logged. Counters for old days are dropped when the day changes.
- **CORS:** `CHAT_CORS_ORIGINS` is a comma-separated list; unset means no CORS middleware (the page is same-origin and needs none). Methods `GET`, `POST`; header `Content-Type`.
- **Page:** one file, `chat/src/chat/static/index.html`, read once at start and served by a route at `/`. Replies are put in the page with `textContent`, never `innerHTML`, so model text cannot inject markup. A restrictive `Content-Security-Policy` header is sent with the page. The session id is generated in the browser (`crypto.randomUUID`, with a `getRandomValues` fallback) and kept in `sessionStorage`; "New conversation" makes a new one.
- **Docs:** `docs_url="/docs"` is turned on; `redoc` stays off. The request log still names only `/chat` and `/health`; other paths are `other`.
- **Render:** `render.yaml` with `runtime: docker`, `dockerfilePath: ./chat/Dockerfile`, `dockerContext: .`, free plan, `healthCheckPath: /health`, `PORT=8000` (the Dockerfile listens on 8000), the limit variables with their defaults, and `GEMINI_API_KEY` with `sync: false` so Render asks for it and the file never holds it.

## Risks

- Counters reset on restart or sleep, so the daily cap is a best effort. Mitigation: the key's own quota and a Google AI Studio spend cap, set by the owner.
- The right `CHAT_TRUSTED_PROXY_HOPS` for Render is verified after the first deploy by sending a request with a forged header; the default is changed if needed.
- First reply after sleep takes up to about a minute; the page says so.
