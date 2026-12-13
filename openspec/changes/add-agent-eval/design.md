## Context

See proposal.md for motivation. `evals/` is a uv project that scores outreach drafts (pydantic records, pure check functions, a runner with exit codes, JSON output) and has no dependency on `agent/`. `agent/` is a separate uv project that returns a validated result (ranked recommendations, rejected ones, a reason for an empty list, the tool calls) and prints it with `--json`. The first live runs showed what a score has to catch: a missing or wrong program, a model that answers without searching, an eleven-search wander on a no-match case, and a rationale that overclaims. The last one is out of scope here (see Non-Goals).

## Goals / Non-Goals

**Goals:**
- Scoring is offline and deterministic: it reads files, calls no model and needs no key, so it runs in CI on every push.
- The two projects stay independent. The only contract between them is a saved-run JSON file.
- A run can be compared with an earlier one: the model name and a prompt version travel with every saved run.

**Non-Goals:**
- Claim-level checking of rationales, an LLM judge, live runs in CI, cost and latency, ranking metrics beyond the first choice. A claim-level check needs its own design and probably a model; it is the next change after this one.
- Sharing code between `evals/` and `agent/`. A little duplication of field names is cheaper than coupling two projects.

## Decisions

**The saved-run file is the contract.** `agent/` writes one JSON file per candidate per run (`candidate_id`, `model`, `prompt_version`, `result`). `evals/` defines its own pydantic model of the part it reads and ignores unknown fields, so adding a field to the agent's result does not break scoring, while removing one that a check needs fails loudly with a field-named error. Alternative: import the agent's result model into `evals/`; rejected because it couples the two projects and their lock files.

**Cases are JSONL, one line per candidate; case id = candidate file name without the extension.** Fields: `id`, `acceptable_programs`, `forbidden_programs`, `max_tool_calls`, and an optional free-text `note` that explains why the answer is what it is (not used by the checks). The candidate itself stays in `data/synthetic/candidates/`, so the agent and the harness read the same file. Alternative: put the expectations inside the candidate file; rejected because the agent must never see the answer key.

**Correctness is judged on the first recommendation; forbidden programs on all of them.** "Acceptable" is a list because several programs can fit a candidate, and the author of the case decides which. An empty list means "no recommendation is correct". Alternative: score the whole ranking (precision at k); rejected for v1 because ten candidates cannot support finer metrics.

**Five checks, two of them decide the exit code.** Expected first choice and forbidden programs fail the run (exit code 1) because they say the answer is wrong. Clean output, search first and tool-call budget are reported only, as the length and tone checks are in the draft harness, because their thresholds are guesses until there are enough runs to tune them. Alternative: fail on everything; rejected for the same reason as before.

**A `--save` option on the agent command writes the saved run.** The prompt version is the first eight hex characters of a SHA-256 over the instruction text sent to the model: the system prompt, the final-answer request, and the tool names and descriptions. It changes when any of them is edited, with nothing to remember. The hint text that an empty search returns is tool output, not instruction text, and is not part of the hash. The model name comes from the model object (the `GEMINI_MODEL` value for a live run). A run that fails is not saved.

**One folder per run label.** A run is a folder such as `data/synthetic/agent_runs/baseline/` holding one file per candidate. Repeated runs for the spread are separate folders. The runner takes one folder per invocation; the README table is built from several invocations by hand, which is acceptable for a handful of rows. Alternative: a runner that compares folders; deferred until the table has more than a few rows.

**`python -m evals agent <cases> <runs-dir>` is a subcommand handled before the old parser.** If the first argument is `agent`, the new runner takes over; otherwise the existing command runs exactly as before, so the current CI step and README keep working. Alternative: convert the command to sub-parsers for both; rejected because it changes a command that already works and is in CI.

**CI replays committed runs.** The `evals` job gets one more step that scores `data/synthetic/agent_runs/baseline/`. This is free and deterministic, and it protects the scoring code, the case file and the committed run from edits that break them. It does not exercise the agent: a prompt change that makes the live agent worse is not seen until someone runs the agent live, saves a new run and commits it. That is the price of keeping the key and the cost out of CI, and the README says so.

## Risks / Trade-offs

- [Ten candidates and one or a few runs per model is a small sample] → Report counts, not percentages; repeat each candidate and look at the spread before drawing a conclusion; say so in the README.
- [Acceptable and forbidden lists are the case author's judgment] → Each case carries a note on why; review them against the catalog once, and treat a failing case as a prompt to re-read the case as well as the agent.
- [The replayed baseline can drift from what the live agent does] → Refreshing it is an explicit, reviewed commit; the prompt version in the file shows when it is stale compared with the current prompt.
- [A check passes for a wrong reason: the model searched first once by luck] → The search-first check only reads the first tool call; repeated runs show how often it holds.
- [Saved runs contain model-written rationales] → They are generated from synthetic data only; read them before committing.

## Open Questions

- Whether the claim-level check should be a rule-based approximation or an LLM judge. Decided for the next change, not here.
- Whether the runner should compare several run folders in one report. It can wait until the README table needs it.
