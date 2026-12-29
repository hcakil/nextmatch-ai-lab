## 1. Service

- [ ] 1.1 Add `GET /img/{name}` with the two-name allowlist and `image/svg+xml`; add `img-src 'self'` to the CSP
- [ ] 1.2 Dockerfile copies `docs/img/*.svg`; `.dockerignore` allows them

## 2. Page

- [ ] 2.1 Rewrite `index.html`: hero, chat panel with example prompts, "How it works" with both diagrams, footer with GitHub and `/docs` links and the "Example data for illustration" line
- [ ] 2.2 Waking-up state after the threshold; limit and error messages shown as returned
- [ ] 2.3 Responsive layout, readable in light and dark, keyboard and screen-reader friendly (labels, focus, `aria-live`)

## 3. Tests and docs

- [ ] 3.1 Tests: page content and order, no "demo"/"synthetic" in visible text, footer line, no external resources, CSP, diagram route (200, content type, 404 for other names and `..`)
- [ ] 3.2 Update `chat/README.md`, root README and `docs/PROGRESS.md`; drop "Chat web page" from the `add-chat-demo-deploy` delta
- [ ] 3.3 Local run: page loads, chat works with a fake or real key, both diagrams show; JS syntax check
- [ ] 3.4 Push; CI green; Render redeploy live and the new page served at the public URL
