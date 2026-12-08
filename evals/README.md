# evals

Offline eval harness that scores outreach email drafts with rule-based checks
(grounding of citations, length and tone). All data is synthetic.

Status: skeleton. See `openspec/changes/add-eval-harness/` for the spec.

## Setup

This project has its own environment, separate from `learning/`:

```
cd evals
uv sync
uv run pytest
```
