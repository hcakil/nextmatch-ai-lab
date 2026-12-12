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

Collected while building; task 6.3 will complete this list after live runs.

- **Keyword search only.** Word forms match ("monitor" and "monitoring", "program" and "programs") through a small suffix-stripping step. Synonyms do not: "cardiac" does not find a program that only says "heart". Forms the rules do not cover ("randomize" and "randomized") stay different.
- **The model may skip a tool.** Validation checks that recommended programs and sources exist in the catalog, but it cannot tell whether the model searched first or answered from its own knowledge. The tool trace in the result shows what was called.
- **Rationale text is not claim-checked.** A rationale can cite a real source id and still say something the source does not support. Only ids are validated.
- **Synthetic data only.** A small fictional catalog (16 programs, 22 publications), so results show how the agent behaves, not how good real recommendations would be.
