# learning

Course exercises, kept to show the learning path. They are **not** the main project; the main project is in `evals/`, `agent/` and `data/`.

`hf-agents-course/langgraph-email/` is from Unit 2 of the Hugging Face Agents Course (LangGraph):

- `email_workflow.py`: an email workflow as a graph (classify an email, then draft a reply or drop it), with every run traced in Langfuse.
- `document_agent.py`: a document analysis graph with tools and an image input.
- `visualize_graph.py`: draws the workflow graph.

Everything here uses made-up or public course data. It has its own environment (`uv sync` in this folder) and its own `.env` (git-ignored; no values are committed).
