## Context

`saving.py` writes `candidate_id`, `model`, `prompt_version` and `result`. `prompt_version` hashes instruction text only; its docstring says tool output is not included. The `evals` loader ignores fields it does not know, so a new field in the saved file does not break scoring or CI. Existing runs (`baseline`, `repeat-1`, `repeat-2`, `limit-1..3`) have no such field.

## Goals / Non-Goals

**Goals:**
- A saved run says which behavior-shaping code produced it, and the value changes by itself when that code changes.

**Non-Goals:**
- Evaluating or enforcing the value anywhere (see the proposal).

## Decisions

**Hash a normalized form of the source of a fixed list of modules: `graph.py`, `tools.py`, `catalog.py`, `validation.py`, `prompt.py` and `models.py`.** These decide what the model sees, what a search returns, how a run is cut off, the structure of the final answer and how it is validated. The files are read from the installed package (next to `saving.py`), so the value is the same in a checkout and in an install. `cli.py`, `saving.py`, `tracing.py` and `loader.py` are left out because they do not change what the model is asked or answers. Alternative: hash every file of the package; rejected because an edit to the command line or to tracing would mark runs as stale for no reason.

**Each file is normalized with `ast.dump(ast.parse(source))` before hashing,** so comment and whitespace edits do not change the version. The dumps of the files are joined in the fixed order and hashed. It can still say "different" for a change that does not alter behavior (a renamed local variable, reordered imports, a changed docstring, which is part of the tree), and it cannot say "same" when the code of these files changed. Alternatives: hash the raw text, which also flags comment edits; rejected because they would mark a run stale for no reason. Hash the compiled bytecode; rejected because it depends on the Python version.

**Same length and algorithm as `prompt_version`** (first 8 hex characters of SHA-256), so the two read alike in a file and in a report.

**`prompt_version` stays as it is.** It still answers "did the instructions change"; `code_version` answers "did the code that runs the instructions change". Folding one into the other would make a prompt-only edit and a code-only edit look the same.

## Risks / Trade-offs

- [A change that is not a behavior change still changes the version] → Accepted: a docstring edit or a renamed variable counts. The cost is a spurious "different", never a missed code change in those files. Comment and whitespace edits do not count.
- [The data loaders are not covered] → They read the catalog files; a change in the data itself is not a code change and is not tracked by either version. Known gap.
- [Old runs have no value] → The READMEs say so; a missing value reads as "recorded before this existed".
- [Reading and parsing source files at run time] → The files are small and always present with the package; if one is missing or does not parse, the command fails with a clear error rather than writing a run with a wrong version. `ast.dump` output can differ between Python versions, so the same code can give a different `code_version` under a different Python minor version; the saved run is compared with runs made under the same Python version (the project pins 3.12).

## Open Questions

- Whether `evals` should print the code version and warn when the runs in a folder carry different ones. Decided in a later change if the need shows up.
