## 1. The version in the saved run

- [x] 1.1 In `agent/src/agent/saving.py` add `code_version()` (first 8 hex of SHA-256 over `ast.dump(ast.parse(source))` of each listed module, joined in a fixed order) and write it as `code_version` in the saved file; tests: the field is present and 8 hex characters; it is the same on two calls; it changes when the code of a hashed file changes and does not change when only a comment or whitespace is edited (point the file list at temp files in the test, not the real source); a file that does not parse fails with a clear error; a failed run still saves nothing

## 2. Say what each version covers

- [x] 2.1 Fix the sentences that say the prompt version spots a stale recording (`README.md` "What CI does, and does not do", `evals/README.md` CI paragraph and saved-runs bullet, `agent/README.md` Results note): what `prompt_version` covers, what `code_version` covers, and that the 60 existing runs have no `code_version`
- [x] 2.2 `docs/PROGRESS.md`; `openspec validate add-code-version --strict`; archive after review
