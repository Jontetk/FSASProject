# FSASProject

The project for the Applied Script course: a small command-line tool that checks how
exposed a password, email address or username already is in publicly known breach data.

You type one value, the script queries two public breach APIs in parallel, and prints a
short summary of the hits.

## Features

- Queries the ProxyNova **COMB** breach index and reports both exact matches and entries
  that merely contain the searched value
- Queries **HaveIBeenPwned** with a SHA-1 k-anonymity range request, so the full hash of
  the input is never sent to the API
- Runs both lookups concurrently with a `ThreadPoolExecutor(max_workers=2)`
- Degrades gracefully when an api call fails (error status, timeout, connection problem or an
  unusable payload): COMB reports `COMB was unavailable at this time, please try again later` and
  HIBP reports `HIBP was unavailable at this time, please try again later`, and the other checks
  still run
- `--no-comb` flag to skip the COMB lookup (HIBP only) and `--offline` flag to skip all
  network calls
- Prints a plaintext-safety warning before prompting, since the COMB query sends the input
  to the API unencrypted
- Generates a password with `secrets` (cryptographically secure randomness) when the prompt
  is left empty, following two rules asked of the user: the length (8-64 characters) and
  whether special characters are allowed
- Checks the entered password against local composition rules: at least eight characters,
  at least one number, one capital letter and one special character
- Categorizes the password as `PASS`, `WARNING` or `CRITICAL` according to how many rules
  are broken, and prints a warning for every failed rule
- Optionally saves the report to a file and records whether `--no-comb`, `--offline` or
  password generation was used
- Provides `--help` and `--version` flags that exit immediately
- Plain command-line output, no config files and no API keys required
- Offline test suite (`pytest`) covering the match counting, the API requests and the
  command-line behaviour
- GitHub Actions CI running the test suite, pylint and the security checks (bandit, pip-audit,
  detect-secrets and CodeQL) on every push and pull request

## Planned features

- **Local wordlist checks**: compare the input against a folder of wordlists (e.g. common
  password lists such as SecLists/rockyou style files) and report in how many lists the
  value appears, so passwords that are only guessable through dictionary attacks are also
  flagged
- **`--offline` mode**: it currently skips both API calls and still prints the local password
  requirements. The planned local wordlist checks would extend offline mode with dictionary
  and breach-corpus comparisons

## Requirements

- Python 3
- `requests` (see `requirements.txt`)
- `pytest` (also in `requirements.txt`) to run the test suite
- Network access: both checks call live third-party APIs, so results are not deterministic
  (the test suite does not need network access)

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Running

```powershell
python main.py            # run both checks
python main.py --no-comb  # skip COMB, run HIBP only
python main.py --offline  # skip all network checks
python main.py --help     # show script information and available flags
python main.py --version  # show the script version
```

Before prompting, the script prints a warning that the COMB check sends the input to the API
in plaintext, so do not enter a password you currently use. The warning only appears when
COMB will actually run (i.e. neither `--offline` nor `--no-comb` is set).

### The script prompts for the value to check:

```text
Enter the password, email or username to be checked, leave empty to generate new password:
```

Leaving it empty runs the password generator, which asks for the two rules and then prints
the result (the generated password is checked against the APIs like any other input):

```text
------Generating password------
Please enter a password length between 8 and 64: 16
Do you want special characters (Y/n)? y
Your generated password is: k7#Qm2vXp!9Ls4Bz
```

### Example output:

```text
API results
------------------------------
COMB exact matches  : 1
COMB close matches  : 4
HIBP occurrences    : 12345

Password requirements
------------------------------
Length
Minimum 8 characters                  : PASS
Character types
At least one number                   : PASS
At least one capital letter           : PASS
At least one special character        : PASS
Overall category                      : PASS (0 of 4 rules broken)

All password requirements are met.
```

After printing the results, the script asks for an optional file name. If a name is entered,
the report is saved to that file. The saved report records whether `--no-comb`, `--offline`
or password generation was used.

### Example output when one api is down:

```text
API results
------------------------------
COMB was unavailable at this time, please try again later
HIBP occurrences    : 12345
```

A source whose request fails is reported instead of crashing: the other check and the password
requirements still run, and the same note is written to a saved report.

### Flags:

- `--no-comb` skips the COMB lookup and reports HIBP only.
- `--offline` skips both API calls, so no network access is used. Local password requirements
  are still printed.
- `--help` displays script information and the available flags, then exits.
- `--version` prints `FSASProject version 1`, then exits.

Non-interactive run (the value is read from stdin):

```powershell
"password123" | python main.py
```

## How it works

| Function | Data source | Result |
| --- | --- | --- |
| `checkComb(pass_input)` | `api.proxynova.com/comb` | Number of exact matches and near matches among the returned `lines`, or `(-1, -1)` when the api call failed |
| `checkHIBP(pass_input)` | `api.pwnedpasswords.com/range/<prefix>` | Occurrence count for the input, `0` when absent and `-1` when the api call failed |
| `checkPasswordRequirements(pass_input)` | Local check | Minimum-length, number, capital-letter and special-character results with an overall category |
| `print_web_results(comb_matches, no_comb, hibp_matches)` | — | Prints the enabled API result sections, an unavailability note for any failed source and their explanations |
| `print_password_results(password_requirements)` | — | Prints rule results, the overall category and warnings |
| `main()` | — | Parses arguments, reads the input, runs enabled checks, prints results and optionally saves a report |

`checkHIBP` SHA-1 hashes the input and sends only the first 5 hex characters; the returned
range is scanned locally for the remaining suffix.

## Tests

The suite lives in [tests/](tests/) and runs with:

```powershell
pytest            # or: python -m pytest
```

It is fully offline and deterministic: every API response is canned by the fixtures in
[tests/conftest.py](tests/conftest.py), and a fixture blocks any real network call, so a test
that accidentally reaches for the live APIs fails instead of making a request.

| Test module | Covers |
| --- | --- |
| [tests/test_comb.py](tests/test_comb.py) | `checkComb` with canned `lines` payloads: exact/close counting, the request it makes (params, timeout) and the `(-1, -1)` result for an api error, timeout, connection failure or malformed payload |
| [tests/test_hibp.py](tests/test_hibp.py) | `checkHIBP` with canned range bodies: found/absent suffix, blank lines, the k-anonymity request (only the 5 character hash prefix is sent) and the `-1` result for an api error, timeout, connection failure or malformed count |
| [tests/test_password.py](tests/test_password.py) | Password generation and the four local password requirements, category thresholds and printed warnings |
| [tests/test_cli.py](tests/test_cli.py) | `main()` end to end: prompts, API checks, password output, unavailable-source reporting, save reports, generated-password information, `--no-comb`, `--offline`, `--help` and `--version` |

## CI

Two GitHub Actions workflows run on every push and pull request:

| Workflow | File | Jobs |
| --- | --- | --- |
| `CI` | [.github/workflows/ci.yml](.github/workflows/ci.yml) | `test` (pytest on Python 3.14 plus an offline CLI smoke run), `lint` (pylint), `security` (bandit, pip-audit, detect-secrets) |
| `CodeQL` | [.github/workflows/codeql.yml](.github/workflows/codeql.yml) | GitHub's own Python analysis, also weekly; findings land in the Security tab instead of failing a job |

What the checks do:

- **pylint** — code quality. `main.py` is linted strictly and `tests/` with the pytest-specific
  rules disabled (`missing-function-docstring`, `redefined-outer-name`, `unused-argument`). Both
  must reach a 10/10 score, and the naming regexes allow the camelCase API functions.
- **bandit** — Python static security analysis: hardcoded credentials, weak crypto, unsafe calls.
  `B101` (assert used) is skipped because those asserts are the test suite.
- **pip-audit** — matches `requirements.txt` against the PyPI advisory database; `--strict` fails
  the run when a dependency has a known vulnerability.
- **detect-secrets** — scans tracked files for leaked keys or tokens and fails on any hit.

The CI tools are installed by the workflow with pinned versions instead of being added to
`requirements.txt`, so the runtime requirements stay just `requests` and `pytest`. The same checks
locally:

```powershell
pip install "pylint==4.2.1" "bandit==1.9.4" "pip-audit==2.10.1" "detect-secrets==1.5.0"

$rgx = '(([a-z_][a-z0-9_]{2,80})|([a-z][a-zA-Z0-9]{2,80})|(_[a-z0-9_]*))$'
python -m pylint main.py --known-first-party=main --function-rgx=$rgx --variable-rgx=$rgx --argument-rgx=$rgx --fail-under=10

$env:PYTHONPATH = "."
python -m pylint tests --known-first-party=main,conftest --function-rgx=$rgx --variable-rgx=$rgx --argument-rgx=$rgx --disable=missing-function-docstring,redefined-outer-name,unused-argument --fail-under=10

bandit -r main.py tests -s B101
pip-audit -r requirements.txt --strict
git ls-files -z | xargs -0 detect-secrets-hook
```

`checkHIBP` hashes with `hashlib.sha1(..., usedforsecurity=False)`: the sha-1 digest is only the
k-anonymity range key and never a security decision, which is what keeps bandit's `B324` quiet and
lets the script run on FIPS-restricted Python builds.

## Notes

- The COMB query sends the search term to the API in plaintext, so avoid checking a password
  you still actively use. The script warns about this before prompting; pass `--no-comb` or
  `--offline` to skip the COMB lookup entirely.
- Everything lives in a single module, `main.py`, with no packages or build step; the `pytest`
  suite in [tests/](tests/) and the CI workflows in [.github/workflows/](.github/workflows/) are
  the extra tooling.

## License

MIT — see [LICENSE](LICENSE).
