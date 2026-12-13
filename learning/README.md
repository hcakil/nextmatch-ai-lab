# learning

Course exercises, kept to show the learning path. They are **not** the main project; the main project is in `evals/`, `agent/` and `data/`.

- `python-basics/`: small Python exercises (a script, an async demo, a test).
- `hf-agents-course/`: the Hugging Face Agents Course.
  - `first-agent/`: the Unit 1 agent (smolagents), from the course template.
  - `langgraph-email/`: Unit 2, LangGraph workflows (an email triage graph traced with Langfuse, and a document analysis graph).
  - `unit3-gala/`: Unit 3, agentic RAG (a BM25 guest lookup plus web search, weather and Hub tools).

Everything here uses public course data or made-up data. It has its own environment (`uv sync` in this folder) and its own `.env` (git-ignored; no values are committed).
