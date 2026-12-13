## Why

The Program Fit Agent is judged today by reading its output. That does not catch a regression when the prompt or model changes, and it says nothing about how often the agent is right. The first live runs also showed failures that reading found by luck: a wrong or missing program for a candidate, a model that answers without searching, and a long search for a case with no answer. An offline harness that scores saved agent runs against known good answers turns those observations into numbers and into a regression test, and gives the repo its second piece of eval evidence next to the draft checks.

## What Changes

- Add a case format to `evals/`: one case per synthetic candidate with the programs that count as a correct first answer, programs that must not appear, and a limit on tool calls. A case with no acceptable program means "no recommendation is the right answer".
- Add a saved-run format: the agent's JSON result plus the candidate id, the model name and a prompt version, stored as one file per candidate per run.
- Add rule-based checks over a saved run: the first recommendation is an acceptable program, no forbidden program appears, nothing was rejected by the agent's own validation, a search happened before the answer, and the tool-call count stays within the limit.
- Add a command `python -m evals agent <cases> <runs-dir>` with a terminal report, a JSON results file and an exit-code policy. The existing `python -m evals <dataset>` command is unchanged.
- Make the agent save a run: `python -m agent <candidate> --save <dir>` writes the saved-run file, so runs are recorded the same way every time.
- Grow the synthetic candidate set to about ten, each with a case, and commit a first set of saved runs so CI can score them without a model.
- Run the agent scoring in CI by replaying the committed saved runs. Live runs stay manual.
- Add a results table to the README (by model and prompt version).

## Capabilities

### New Capabilities
- `agent-eval-cases`: the case format, the saved-run format, and their loading and validation.
- `agent-eval-checks`: the rule-based checks over a saved run and their pass or fail results.
- `agent-eval-runner`: the command-line runner for saved runs, its report, JSON output and exit-code policy.

### Modified Capabilities
- `program-fit-agent`: adds a requirement that a run can be saved with its metadata (candidate id, model name, prompt version).

## Non-goals

- Claim-level checking of the rationale (does the text say only what the sources say). It is a known limit of the agent and a separate, later change, probably with an LLM judge.
- Running the agent live in CI, and any API key in CI.
- Cost, token and latency measurement.
- Ranking quality beyond the first recommendation (no precision at k, no ordering metrics).
- Changing the draft checks or their command.
- Any real candidate, program, faculty member or email. All data is synthetic.

## Impact

- New code in `evals/` (agent models, loader, checks, runner, tests) with no new dependencies.
- A small change in `agent/` (a `--save` option and a prompt version) with tests.
- New data in `data/synthetic/`: more candidates, a cases file, committed saved runs.
- CI: a step in the `evals` job that scores the committed saved runs.
- README of `evals/` and of `agent/`: usage and a results table.
