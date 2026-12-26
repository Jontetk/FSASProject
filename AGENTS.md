# AGENTS.md

Guidance for AI coding agents working in this repository.

## Project overview

FSASProject is a small command-line password/username exposure checker written for the
Applied Script course. It takes one user input and queries two public breach APIs in
parallel, then prints a summary of the results.

Single-module script with a `pytest` suite in `tests/`; no packages and no build step. GitHub
Actions runs the test suite plus pylint and the security checks (bandit, pip-audit, detect-secrets,
CodeQL) on every push and pull request.

## Repository layout

| Path | Purpose |
| --- | --- |
| `main.py` | Entire application: API check functions + CLI entry point |
| `tests/` | `pytest` suite: COMB counting, HIBP range parsing, password requirements and CLI behaviour, all offline |
| `pytest.ini` | Test config (`testpaths = tests`, `pythonpath = .`) so plain `pytest` works |
| `requirements.txt` | Runtime and test dependencies (`requests`, `pytest`) |
| `README.md` | Project description: features, requirements, setup, usage and how it works |
| `LICENSE` | MIT license |
| `.gitignore` | Ignores `.venv/*`, `.pytest_cache/`, `__pycache__/` |
| `.github/skills/commit-push-pr/` | Agent skill: commit/push/PR workflow + PR body template |
| `.github/skills/agent-issue-writer/` | Agent skill: turn a problem/TODO into a structured issue + issue body template |
| `.github/workflows/ci.yml` | CI: pytest on Python 3.14 plus a CLI smoke run, pylint, bandit, pip-audit, detect-secrets |
| `.github/workflows/codeql.yml` | CodeQL Python analysis on push, pull request and weekly |

## Setup and running

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python main.py            # prompts for the password/email/username to check
python main.py --no-comb  # skip the COMB check, run HIBP only
python main.py --offline  # skip all network checks, print local password requirements
python main.py --help     # show script information and available flags
python main.py --version  # print FSASProject version 1

pytest                    # run the offline test suite
```

The script reads the value to check from stdin via `input()`, so it is interactive.
For non-interactive runs, pipe the value in (e.g. `"test" | python main.py`).

Both checks call live third-party APIs (`api.proxynova.com`, `api.pwnedpasswords.com`),
so verification requires network access and results are not deterministic (pass `--offline`
to skip all network calls).

## Code structure (`main.py`)

- `checkComb(pass_input: str)` — queries the ProxyNova COMB API and returns
  `(exact_matches, near_matches)` from the returned `lines` array, or `(-1, -1)` when the api call
  failed.
- `checkHIBP(pass_input: str)` — HaveIBeenPwned k-anonymity range query: SHA-1 the
  input, send only the first 5 hex chars as the URL prefix, scan the returned range for the
  remaining suffix and return the occurrence count (`0` if absent, `-1` when the api call failed).
- `checkPasswordRequirements(pass_input: str)` — checks the minimum length, number,
  capital letter and special character rules, then categorizes the result.
- `print_web_results(...)` / `print_password_results(...)` — print the API and local
  password requirement results.
- `main()` — parses arguments (`--offline`, `--no-comb`, `--help`, `--version`), prints a plaintext-safety warning
  when COMB will run, reads user input, runs the enabled checks concurrently with a
  `ThreadPoolExecutor(max_workers=2)` (`--no-comb` skips `checkComb`, `--offline` skips the
  whole executor), prints results and optionally saves the report.

Keep new API checks in this style: one function per data source, the `requests.get(..., timeout=10)`
call, `response.raise_for_status()` and the response parsing all inside one `try` whose
`except Exception` (with `# pylint: disable=broad-exception-caught`) returns the `-1` unavailable
sentinel, a typed signature and a Google-style docstring. Add the new function to the executor in
`main()` and to the printed output block, and guard it with the same `offline`/`no_comb` conditions
so the flags still disable it. Add tests only when the user explicitly asks for them.

## Conventions

- Python 3 with type hints on function parameters (no return annotations are used);
  standard library first, third-party deps only when genuinely needed (and then add them
  to `requirements.txt`).
- Every network call must set an explicit `timeout` and call `raise_for_status()`.
- A source whose request fails (error status, timeout, connection error or an unusable payload)
  must not crash the run: the `requests.get` call, `raise_for_status()` and the response parsing
  all stay inside the `try`, the check catches `Exception` and returns its `-1` sentinel, and
  `print_web_results` prints `"<source> was unavailable at this time, please try again later"`
  instead of the counts. Those two `except Exception:` lines carry
  `# pylint: disable=broad-exception-caught`, the repository's only intentional pylint disable.
- The COMB check sends the input to the API in plaintext; `main()` prints a warning before
  prompting and `--no-comb`/`--offline` disable it. Guard any new plaintext-sending check the
  same way.
- Docstrings are Google style (`Args:` / `Returns:` sections), as used in the existing functions.
- Output is plain `print()` aligned with `f"{'label':20}: {value}"`; no logging framework.
- No secrets, credentials or API keys are used by these APIs — do not introduce any.
- Never commit real passwords/personal data used for manual testing.
- Hashes used only as lookup keys (the HIBP sha-1 range key) must be called with
  `usedforsecurity=False`, otherwise bandit reports B324 and the CI security job fails.
- A password-named variable compared to a string literal (`pass_input == ""`) trips bandit's B105
  hardcoded-password rule even when the literal is empty: test the value's truthiness
  (`if not pass_input:`) instead, and keep `# nosec B105` for comparisons that are genuinely
  intentional.
- Keep CI tooling (`pylint`, `bandit`, `pip-audit`, `detect-secrets`) out of `requirements.txt`;
  the workflows install pinned versions themselves so the runtime requirements stay minimal.
- Keep the code clean for the CI checks: `main.py` needs a module docstring and a 10/10 pylint
  score, and function names stay camelCase (the workflows pass naming regexes that allow it).

## Testing / verification

Testing is user-triggered. Do not run tests, add tests, or perform verification unless the user
explicitly asks you to test. When asked to write code, write the code and stop without testing it.
When asked to test, use the appropriate existing test command and report the results.

The test suite is offline, deterministic and finishes in well under a second:

```powershell
pytest                        # or: python -m pytest
pytest tests/test_cli.py -v   # a single module
```

- Tests live in `tests/` and never call the live APIs. `tests/conftest.py` provides the `api`
  fixture (a `FakeApi` that answers `requests.get` from canned `FakeResponse` objects and
  records every call) plus an autouse `block_live_network` fixture that fails any test trying
  a real request.
- Test each check through the `api` fixture by feeding it a canned response body, and test the
  printed behaviour through the `run_cli` fixture in `tests/test_cli.py`; assert on the recorded
  request (URL, params, `timeout`) whenever a change affects what is sent to an api.
- Keep the suite deterministic: canned responses only, no live calls, and no real passwords or
  personal data in test inputs.

### Checks CI runs for you

Do not install or run `pylint`, `bandit`, `pip-audit` or `detect-secrets` locally unless the user
explicitly asks for that check. The workflows install pinned versions of them and run them on every
push and pull request, and their job output is the report to act on. Write code that satisfies them
instead and let CI find the rest.

- `test` — `python -m pytest -v` on Python 3.14 plus an offline CLI smoke run
  (`printf "smoke-test-value\n\n" | python main.py --offline`).
- `lint` — pylint must reach 10/10 for `main.py` and for `tests/` (only `missing-function-docstring`,
  `redefined-outer-name` and `unused-argument` are disabled there), using the naming regexes the
  workflow passes, which is what keeps camelCase function names allowed.
- `security` — bandit reports no issues (`B101` is skipped because the asserts are the test suite),
  pip-audit finds no known vulnerability in `requirements.txt`, and detect-secrets finds nothing in
  the tracked files.
- `.github/workflows/codeql.yml` adds CodeQL; its findings show up in the Security tab rather than
  failing a job — clear them instead of leaving them open.
- If a CI job fails, fix the code and push again. Do not add these tools to `requirements.txt`, do
  not disable a check, and do not add `# nosec` unless the flagged line is genuinely intentional
  (the `broad-exception-caught` disable on the two api checks is exactly such a case).

### Optional manual run

A live end to end run is not required to finish a change — the offline suite covers the CLI
behaviour — and it needs network access, so leave it to whoever is reviewing:

```powershell
"password123" | python main.py
```

Expected shape of the output:

```text
API results
------------------------------
COMB exact matches  : 1
COMB close matches  : 4
HIBP occurrences    : 12345

Password requirements
------------------------------
Minimum 8 characters                  : PASS
At least one number                   : PASS
At least one capital letter           : PASS
At least one special character        : PASS
Overall category                      : PASS (0 of 4 rules broken)
```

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
