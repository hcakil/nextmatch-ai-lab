## 1. Guardrails

- [ ] 1.1 `limits.py`: per-IP and global daily counters with an injected clock, client-IP rule, env reading; unit tests (limits, day change, rejected not counted, forged header, hops 0)
- [ ] 1.2 Wire limits and CORS into `create_app` and `python -m chat`; the 429 `demo_limit_reached` with `Retry-After`; tests through the test client (per-IP, global, other IP unaffected, 422 not counted, CORS listed and unlisted origin, no limits by default)

## 2. Page and docs

- [ ] 2.1 `static/index.html` and the `/` route with its Content-Security-Policy; `/docs` on; tests (page content, header, docs route, `/` not logged by name)

## 3. Deployment

- [ ] 3.1 `render.yaml`, `CLAUDE.md` published list, README "Try it live" section and `chat/README.md` (limits, variables, how to deploy); a test that `render.yaml` holds no key value
- [ ] 3.2 `run_cases --url` (send each turn to a running service over HTTP instead of in process, same transcript format); tests with the test client
- [ ] 3.3 Owner deploys in Render; verify `/health`, the proxy-hops setting with a forged header, and the page; run the four scripted conversations against the public URL and record the result
