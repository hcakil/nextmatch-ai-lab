# CLAUDE.md — nextmatch-ai-lab

This folder is Hazim's workspace for the transition to AI Engineer / Applied AI. In every new chat, read this file first, then `docs/PROGRESS.md` and the file for the current week. A local, git-ignored `docs/00-PLAN.md` holds the overall plan; read it too if it exists.

## Who and why
- Hazim: 9+ years of software engineering, 6.5+ years of production Flutter/Dart; TypeScript/Node, Firebase, API design, testing, incident management.
- Target role: Applied AI / Forward Deployed Engineer, alongside AI Product Engineer. Classic ML engineer is not the goal.
- Proof: not certificates but one working public project: the NextMatchAI AI layer (eval harness + Program Fit Agent + MCP).

## How we work
- Language: talk to Hazim in Turkish. Everything written into the repo is in English: code, comments, docs, README and commit messages (interviewers abroad will read them).
- Review mode (since Week 3, time is short): Claude writes the code, Hazim reads and reviews it. Short explanation first (what and why, in a few lines), then write the code in small steps so each step can be read. Hazim may ask to write a specific part themselves; then Claude reviews instead.
- Stay in scope: do only what Hazim asked. If you notice something else (a bug, a fix, a dependency, a refactor), report it and ask first; never change files, dependencies or config without permission. A question like "should I fix it?" needs an answer before acting. Unrequested fixes take away Hazim's chance to learn.
- Spec-first: before starting a new part, write a short spec with OpenSpec (Hazim prefers OpenSpec; BMAD is too long).
- At the end of every session, add the date, what was done, where we got stuck and the next step to `docs/PROGRESS.md`.
- When suggesting something, cite sources; do not state uncertain things as fact.

## Hard rules
- NextMatchAI production code is private: do not copy code into this folder from the private NextMatchAI repositories. Use only concepts and interfaces as reference.
- Real user data, faculty emails, campaign data and API keys never go into this folder or the public repo. All example data is synthetic.
- `.env` files never go into git; use `.env.example`.
- Do not spend time on setups that need an Azure account (for the Microsoft course, Foundry Local or reading is enough).

## Folder structure (target)
```
nextmatch-ai-lab/
  CLAUDE.md
  README.md
  docs/            plan, weekly files, spec, resources, progress
  learning/        course exercises (python-basics, hf-agents-course, ...)
  evals/           Python eval harness (core of the public repo)
  agent/           Program Fit Agent
  mcp/             MCP server
  data/synthetic/  synthetic example data
```
