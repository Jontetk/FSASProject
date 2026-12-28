# AGENTS.md

Guidance for AI coding agents working in this repository.

## Project overview

FSASProject is a small command-line password/username exposure checker written for the
Applied Script course. It takes one user input, queries two public breach APIs in
parallel, scans every file in the local `wordlists/` folder for that value and prints a summary
of the results. When the value did not pass all checks it asks whether to check another one.

Single-module script with a `pytest` suite in `tests/`; no packages and no build step. GitHub
Actions runs the test suite plus pylint and the security checks (bandit, pip-audit, detect-secrets,
CodeQL) on every push and pull request.

## Repository layout

| Path | Purpose |
| --- | --- |
| `main.py` | Entire application: API check functions, wordlist scan + CLI entry point |
| `tests/` | `pytest` suite: COMB counting, HIBP range parsing, password requirements, wordlist scanning and CLI behaviour, all offline |
| `wordlists/` | Where whoever runs the script drops their own wordlists. Only `PLACE_WORDLISTS_HERE!` is tracked, everything else in the folder is ignored |
| `pytest.ini` | Test config (`testpaths = tests`, `pythonpath = .`) so plain `pytest` works |
| `requirements.txt` | Runtime and test dependencies (`requests`, `pytest`) |
| `README.md` | Project description: features, requirements, setup, usage and how it works |
| `VISION.md` | Original course vision (Swedish): the intended flow, the status of each planned feature and the definition of done |
| `LICENSE` | MIT license |
| `.gitignore` | Ignores `.venv/*`, `.pytest_cache/`, `__pycache__/` and `wordlists/*` except the placeholder |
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
python main.py --offline  # skip all network checks, still scans wordlists + password rules
python main.py --help     # show script information and available flags
python main.py --version  # print FSASProject version 1

pytest                    # run the offline test suite
```

The script reads the value to check from stdin via `input()`, so it is interactive. It also asks
for an optional report file name and, when the value did not pass all checks, whether to restart.
For non-interactive runs, pipe the answers in:

```powershell
"test`n`nn" | python main.py   # the value, an empty file name, then n to the restart question
```

Both api checks call live third-party APIs (`api.proxynova.com`, `api.pwnedpasswords.com`),
so verification requires network access and results are not deterministic (pass `--offline`
to skip all network calls). The wordlist scan needs no network: it reads the files directly
inside `wordlists/`, and does nothing when that folder is missing or holds no files.

## Code structure (`main.py`)

- `checkComb(pass_input: str)` — queries the ProxyNova COMB API and returns
  `(exact_matches, near_matches)` from the returned `lines` array, or `(-1, -1)` when the api call
  failed.
- `checkHIBP(pass_input: str)` — HaveIBeenPwned k-anonymity range query: SHA-1 the
  input, send only the first 5 hex chars as the URL prefix, scan the returned range for the
  remaining suffix and return the occurrence count (`0` if absent, `-1` when the api call failed).
- `checkPasswordRequirements(pass_input: str)` — checks the minimum length, number,
  capital letter and special character rules, then categorizes the result.
- `scanWordlistFile(file_path: str, pass_input: str)` — reads one wordlist file as bytes and
  compares each stripped line with `pass_input.encode("utf-8")` and `pass_input.encode("latin-1")`
  (the latin-1 candidate is skipped when the value cannot be encoded that way), strips a leading
  byte order mark from the first line and returns at most one `{"file", "line", "text"}` dict: the
  scan stops at the first hit in the file. An unreadable file returns `[]`.
- `scanWordlist(pass_input: str)` — scans every file directly inside the relative `wordlists`
  directory with a `ThreadPoolExecutor(max_workers=min(8, len(files)))`, sorts the hits by file
  name and line number, and returns `None` when the directory is missing, unreadable or holds no
  files (`[]` means it was scanned without a hit).
- `print_web_results(...)` / `print_wordlist_results(...)` / `print_password_results(...)` —
  print the API, wordlist and local password requirement results.
- `parseArguments()` — returns the `--offline` and `--no-comb` flags from `argparse`.
- `checkFailed(...)` — True when a source matched the value or a password rule was broken. An
  unavailable api (`-1`) is not a failure, and `bool(comb_matches)` is what keeps `--no-comb`
  (an empty dict) from raising a `KeyError`.
- `askForRestart()` — asks whether to check another value, re-asking anything that is neither
  `y`/empty nor `n`.
- `saveReport(save_results, offline, no_comb, generate, results)` — writes the same report to a
  file by temporarily redirecting `sys.stdout`; the four result values travel in one dict so the
  signature stays within pylint's argument limit.
- `main()` — parses arguments, prints a plaintext-safety warning when COMB will run and loops
  over whole runs (`run = True; while run:`): read input, `checkPasswordRequirements`, the api
  checks concurrently with a `ThreadPoolExecutor(max_workers=2)` (`--no-comb` skips `checkComb`,
  `--offline` skips the whole executor and its printing), then `scanWordlist` after the api calls
  have finished, print the three result sections, optionally `saveReport`, and finally
  `if checkFailed(...): run = askForRestart()` else `run = False`.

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
- Wordlist files are read as bytes (`open(path, "rb")`) and matched against the utf-8 and latin-1
  encodings of the input. Never decode a whole wordlist: released lists mix encodings and a text
  read raises `UnicodeDecodeError`. Only a matching line is decoded, with
  `decode("utf-8", errors="replace")`, and only for printing.
- The wordlist directory is the relative path `"wordlists"`, its subfolders are not scanned, and
  each file reports at most its first hit. Real lists are dropped in by the person running the
  script and are git-ignored; keep `wordlists/PLACE_WORDLISTS_HERE!` as the tracked placeholder.
- `main()` is close to the pylint complexity limits (15 locals, 12 branches, 50 statements,
  5 arguments, 100 characters per line). When a change pushes it over, extract a helper function
  rather than raising a limit or disabling a check.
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
  score, and its function names stay camelCase (the workflows pass naming regexes that allow it).
  The same regexes only allow camelCase without underscores, so names in `tests/` stay snake_case
  (`test_scan_wordlist_file_...`, not `test_scanWordlistFile_...`).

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
- `run_cli` answers the prompts in order: the value, the report file name and the answers that
  follow (`answers=`, which defaults to the single `n` that ends the restart question). It also
  replaces `main.scanWordlist` with a stub (`wordlist=`), so CLI tests never read the repository's
  own `wordlists/` folder. A run that did not pass all checks now asks for a restart, so the prompt
  assertions of a failing run end with the restart question.
- The real file scanning is tested in `tests/test_wordlist.py`, which uses `monkeypatch.chdir`
  and a temporary `wordlists/` folder; wordlist fixtures are written as bytes so mixed encodings
  can be reproduced exactly.
- Keep the suite deterministic: canned responses only, no live calls, and no real passwords or
  personal data in test inputs.

### Checks CI runs for you

Do not install or run `pylint`, `bandit`, `pip-audit` or `detect-secrets` locally unless the user
explicitly asks for that check. The workflows install pinned versions of them and run them on every
push and pull request, and their job output is the report to act on. Write code that satisfies them
instead and let CI find the rest.

- `test` — `python -m pytest -v` on Python 3.14 plus an offline CLI smoke run
  (`printf "smoke-test-value\n\nn\n" | python main.py --offline`, where the last answer is the
  reply to the restart question).
- `lint` — pylint must reach 10/10 for `main.py` and for `tests/` (only `missing-function-docstring`,
  `redefined-outer-name` and `unused-argument` are disabled there), using the naming regexes the
  workflow passes: they allow the camelCase names of `main.py` and snake_case names everywhere else.
  Asserting `not value` instead of `value == []` keeps C1803 quiet.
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
"password123`n`nn" | python main.py
```

Expected shape of the output:

```text
API results
------------------------------
COMB exact matches  : 1
COMB close matches  : 4
HIBP occurrences    : 12345

Wordlist results
------------------------------
Wordlist matches    : 1
Matching files      : 1

rockyou.txt             : line  14853: password123

Password requirements
------------------------------
Length
Minimum 8 characters                  : PASS
Character types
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
