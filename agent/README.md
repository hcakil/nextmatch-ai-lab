# agent

The Program Fit Agent: given a synthetic candidate profile, it searches a synthetic program catalog and returns a ranked list of programs, each with a rationale and the ids of the sources behind it. All data is synthetic.

Status: work in progress (OpenSpec change `add-program-fit-agent`). The sections below are filled in as the change is implemented.

## Quick start

This project has its own environment, separate from `learning/` and `evals/`:

```
cd agent
uv sync
uv run pytest
```

Live runs need a Gemini key: copy `.env.example` to `.env` and fill it in. Tests never call a model.

## Known limits

To be written when the agent runs (see task 6.3).
