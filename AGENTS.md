# AGENTS.md

Guidance for AI coding agents working in this repository.

## Project overview

FSASProject is a small command-line password/username exposure checker written for the
Applied Script course. It takes one user input and queries two public breach APIs in
parallel, then prints a summary of the results.

Single-module script, no packages, no build step, no tests, no linter/formatter configured.

## Repository layout

| Path | Purpose |
| --- | --- |
| `main.py` | Entire application: API check functions + CLI entry point |
| `requirements.txt` | Runtime dependencies (currently only `requests`) |
| `README.md` | Project description: features, requirements, setup, usage and how it works |
| `LICENSE` | MIT license |
| `.gitignore` | Ignores `.venv/*` |
| `.github/skills/commit-push-pr/` | Agent skill: commit/push/PR workflow + PR body template |
| `.github/skills/agent-issue-writer/` | Agent skill: turn a problem/TODO into a structured issue + issue body template |

## Setup and running

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python main.py            # prompts for the password/email/username to check
python main.py --no-comb  # skip the COMB check, run HIBP only
python main.py --offline  # skip all network checks (no results printed)
```

The script reads the value to check from stdin via `input()`, so it is interactive.
For non-interactive runs, pipe the value in (e.g. `"test" | python main.py`).

Both checks call live third-party APIs (`api.proxynova.com`, `api.pwnedpasswords.com`),
so verification requires network access and results are not deterministic (pass `--offline`
to skip all network calls).

## Code structure (`main.py`)

- `checkComb(pass_input: str)` — queries the ProxyNova COMB API and returns
  `(exact_matches, near_matches)` from the returned `lines` array.
- `checkHIBP(pass_input: str)` — HaveIBeenPwned k-anonymity range query: SHA-1 the
  input, send only the first 5 hex chars as the URL prefix, scan the returned range for the
  remaining suffix and return the occurrence count (`0` if absent).
- `main()` — parses arguments (`--offline`, `--no-comb`), prints a plaintext-safety warning
  when COMB will run, reads user input, runs the enabled checks concurrently with a
  `ThreadPoolExecutor(max_workers=2)` (`--no-comb` skips `checkComb`, `--offline` skips the
  whole executor), then prints the aligned results table for whichever checks ran.

Keep new API checks in this style: one function per data source, `requests.get(..., timeout=10)`,
`response.raise_for_status()`, a typed signature, and a Google-style docstring. Add the new
function to the executor in `main()` and to the printed output block, and guard it with the
same `offline`/`no_comb` conditions so the flags still disable it.

## Conventions

- Python 3 with type hints on function parameters (no return annotations are used);
  standard library first, third-party deps only when genuinely needed (and then add them
  to `requirements.txt`).
- Every network call must set an explicit `timeout` and call `raise_for_status()`.
- The COMB check sends the input to the API in plaintext; `main()` prints a warning before
  prompting and `--no-comb`/`--offline` disable it. Guard any new plaintext-sending check the
  same way.
- Docstrings are Google style (`Args:` / `Returns:` sections), as used in the existing functions.
- Output is plain `print()` aligned with `f"{'label':20}: {value}"`; no logging framework.
- No secrets, credentials or API keys are used by these APIs — do not introduce any.
- Never commit real passwords/personal data used for manual testing.

## Testing / verification

There is no test suite or CI. Verify changes by running the script end to end:

```powershell
"password123" | python main.py
```

Expected shape of the output:

```text
Check results
------------------------------
COMB exact matches  : 1
COMB close matches  : 4
HIBP occurrences    : 12345
```

If you add tests, put them in `tests/` with `pytest` and add `pytest` to `requirements.txt`.
Prefer testing the pure parsing/matching logic (e.g. counting COMB matches, HIBP range-line
parsing) with mocked responses rather than hitting live APIs.

## Git workflow

- Default branch: `main`. Work happens on topic branches named `feat/<short-name>`
  (e.g. `feat/check-api`, `feat/take-user-input`) and is merged into `main` via pull requests.
- Commit messages are short imperative summaries ("Added HIBP api and output").
- Do not commit directly to `main`; open a PR from the topic branch.
- When opening an issue, follow the `agent-issue-writer` skill in
  `.github/skills/agent-issue-writer/`: check for an existing issue first, ground the report in the
  code, use the sections that fit the input (Description, Expected Behavior, Proposed Solution, Why Is
  This Important?, Acceptance Criteria), and keep the closing sentence in the body recording that the
  skill created the issue.
- Do not spend time on git bookkeeping (`git status`, `git log`, verifying the branch or
  that the working tree is up to date). Assume you are already on the correct topic branch
  at the latest commit, and only use git when asked to commit, branch, or open a PR.
- When committing and opening a PR, follow the `commit-push-pr` skill in
  `.github/skills/commit-push-pr/`: branch naming, commit message style, the `Co-authored-by`
  trailer for agent-authored commits, the PR body template in `pr-template.md`, and the note in
  the PR body recording that the `commit-push-pr` skill was used.
