## Why

A saved run records the model and a `prompt_version`, which hashes the system prompt, the final-answer request and the tool descriptions. The search limit changed the graph and the text a search returns, and the hash did not move: the runs from before and after carry the same `5d2c1a66`, and only the folder name tells them apart. The READMEs say a stale recording can be spotted through that hash, which is no longer true for this kind of change. A saved run needs a second version that follows the code that shapes a run.

## What Changes

- A saved run gets a new field `code_version`: a short hash of the parsed form (`ast.dump(ast.parse(source))`) of the source files that decide how a run behaves (the graph, the tools, the catalog search, the validation, the prompt module and the answer models). Editing the code of any of them changes it, without a person updating it by hand; comment and whitespace edits do not.
- `prompt_version` is unchanged.
- The READMEs say what each version covers and that runs saved before this change have no `code_version`.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `program-fit-agent`: the requirement for saving a run with its metadata also covers a code version.

## Non-goals

- Backfilling `code_version` into the existing 60 runs, or re-recording them. They stay as they are and are known to have none.
- Showing `code_version` in the `evals` report, or failing CI when the code and the committed run disagree. Loading already ignores the new field. Both are possible later changes; a failing check would force a new live run after every edit, even a comment.
- Using the git commit as the version: it is not available outside a checkout and changes with every commit, including documentation.
- Changing how `prompt_version` is computed.

## Impact

- `agent/`: `saving.py` (the hash and the saved field), tests, README.
- `evals/README.md` and the root `README.md`: the sentences about what a saved run's version tells.
- No change to `evals/` code, the data, or CI.
