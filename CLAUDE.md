# CLAUDE.md — nextmatch-ai-lab

This file tells Claude Code how this repository is built. In every new chat, read it first, then `docs/PROGRESS.md` and the file for the current week.

## How we work
- Language: everything written into the repo is in English: code, comments, docs, README and commit messages. The owner talks to Claude in Turkish and Claude answers in Turkish in chat.
- Review mode: Claude writes the code, the owner reads and reviews it. Short explanation first (what and why, in a few lines), then write the code in small steps so each step can be read. The owner may ask to write a specific part themselves; then Claude reviews instead.
- Stay in scope: do only what the owner asked. If you notice something else (a bug, a fix, a dependency, a refactor), report it and ask first; never change files, dependencies or config without permission. A question like "should I fix it?" needs an answer before acting.
- Spec-first: before starting a new part, write a short spec with [OpenSpec](https://github.com/Fission-AI/OpenSpec), kept short.
- At the end of every session, add the date, what was done, where we got stuck and the next step to `docs/PROGRESS.md`.
- When suggesting something, cite sources; do not state uncertain things as fact.

## Hard rules
- NextMatchAI production code is private: do not copy code into this folder from the private NextMatchAI repositories. Use only concepts and interfaces as reference.
- Real user data, faculty emails, campaign data and API keys never go into this folder or the public repo. All example data is synthetic.
- `.env` files never go into git; use `.env.example`.
- `learning/` is local by default. Course exercises, course notes (for example on the Microsoft AI Agents course) and any spec written for learning stay out of git; `.gitignore` re-includes only the published paths (today `learning/hf-agents-course/langgraph-email/`). Do not create OpenSpec changes for learning work under `openspec/`; keep such notes under `learning/`. Publishing anything new from `learning/` needs the owner's explicit OK. `openspec/` itself is for the project (`evals/`, `agent/`, `mcp/`, `chat/`, `review/`) and stays public.

## Repository and publishing
- This folder is the working copy of the public repository `github.com/hcakil/nextmatch-ai-lab` (branch `main`). Every commit and push is visible to anyone.
- Published: `evals/`, `agent/`, `mcp/`, `chat/`, `review/`, `data/synthetic/`, `openspec/`, `docs/` (except `docs/00-PLAN.md`), `README.md`, `CLAUDE.md`, `LICENSE`, `render.yaml`, `.github/`, and the paths `.gitignore` re-includes under `learning/`.
- Never pushed (git-ignored, local only): `.env` files, `docs/00-PLAN.md`, everything else under `learning/` (course exercises, course notes, certificates), run outputs such as `results.json` and `agent-results.json`.
- Personal or career content (job search, interviews, pay, private plans) never goes into tracked files, commit messages or `docs/PROGRESS.md`.
- Commits are authored by the owner. Do not add `Co-Authored-By` or other attribution trailers to commit messages.
- Before every push: `git status` lists only the intended files, and the diff has no keys, real e-mail addresses, real user data or personal notes. A new top-level folder or a file outside the published list needs the owner's OK first.
- Never force-push `main`, rewrite history, rename or delete the repository, or change its visibility without the owner's explicit OK.

## Folder structure
```
nextmatch-ai-lab/
  CLAUDE.md
  README.md
  docs/            weekly files, spec, resources, progress
  learning/        course exercise: the LangGraph email workflow (hf-agents-course/langgraph-email)
  evals/           Python eval harness (core of the public repo)
  agent/           Program Fit Agent
  mcp/             MCP server
  chat/            conversational service (FastAPI) on top of the agent
  review/          supervisor graph: the agent plus a reviewer of each rationale sentence
  data/synthetic/  synthetic example data
```
