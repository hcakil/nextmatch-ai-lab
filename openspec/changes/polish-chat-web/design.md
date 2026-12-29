## Context

The page is one HTML file in `chat/src/chat/static/`, served by `app.py` with a strict CSP. The two diagrams live in `docs/img/` and are used by the root README.

## Decisions

- **One file, hand-written.** HTML, CSS and a small script in `index.html`; system font stack, a few CSS variables, `prefers-color-scheme` aware, a single breakpoint at about 860 px (chat above "How it works" on small screens). No build step and nothing to bundle.
- **Diagrams by route, not copies.** The files stay in `docs/img/` (one source for README and site). `app.py` resolves `Path(__file__).parents[3] / "docs" / "img"`, which is the repository root in a checkout and `/app` in the image, and serves only an allowlist of the two names, so `..` and other names give 404. The Dockerfile copies `docs/img/*.svg`; `.dockerignore` allows them. The page shows them with `<img>` (SVG in an image cannot run script); CSP gains `img-src 'self'`.
- **Waking-up state.** The first message starts a timer of 6 seconds; if the reply has not come, the waiting bubble changes to the friendly text. No polling and no extra endpoint.
- **Example prompts** are buttons that fill and submit the form, using the same code path as typing.
- **Wording.** "Demo" and "synthetic" are removed from the page only; docs, README and code may still say them. Test strips tags, script and style and checks the visible text.
- **Supersedes the page requirement of `add-chat-demo-deploy`.** Before that change is archived its "Chat web page" requirement is removed from its delta, so the main spec carries only `chat-site`.

## Risks

- A 25 KB SVG in an `<img>` is fixed-size text; on a 360 px screen it is scaled down and small. Mitigation: each diagram is in a link that opens the file full size.
- The wording rule hides that the data is made up only in the interface; the footer line and README keep it honest.
