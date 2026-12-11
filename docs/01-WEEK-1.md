# Week 1 — 25–30 November 2026

Goal: a working Python environment, the HF basic certificate, the first spec for the eval harness.
Total time: ~10–11 hours.

## Wednesday 25 Nov — Setup (1.5 hours)
- [x] Check the Python version (`python3 --version`, 3.11+ targeted); install `uv` and create a virtual environment under `learning/`
- [x] `git init`, `.gitignore` (.env, .venv, __pycache__, .DS_Store), `.env.example`
- [x] Create a Hugging Face account, enroll in the HF Agents Course, read Unit 0
- [x] Decide which LLM API to use (NextMatchAI already uses Gemini; the HF course offers its own options) and put the key in `.env`

## Thursday 26 Nov — Python (2 hours)
- [ ] Python tutorial: data structures, classes, dataclass / pydantic, typing, `async`/`await`
- [x] A small FastAPI service under `learning/python-basics/`: `/health` and `/echo`
- [x] Two small tests with pytest

## Friday 27 Nov — HF Unit 1, first half (2 hours)
- [x] What an agent is, the role of the LLM, tools, the Thought → Action → Observation loop
- [x] Notes on Unit 1 (kept on paper, not in the repo)

## Saturday 28 Nov — HF Unit 1, second half (3 hours)
- [x] Unit 1 practice and quiz → basic certificate
- [x] Save the certificate (`unit1-certificate.webp`) and add a note to `PROGRESS.md`

## Sunday 29 Nov — Eval harness spec (2–3 hours)
- [x] Write a spec for `evals/` with OpenSpec: what is measured (grounding, personalization, length/tone, cost, latency), example data format, success criteria
- [x] Write 5 synthetic example records (candidate + faculty + PubMed-like abstract + expected properties)

## Weekend check
- [x] `PROGRESS.md` is up to date
- [x] Create the Week 2 file (`01-WEEK-2.md`) together
