# FSASProject

The project for the Applied Script course: a small command-line tool that checks how
exposed a password, email address or username already is in publicly known breach data.

You type one value, the script queries two public breach APIs in parallel, scans every wordlist
file in the local `wordlists/` folder, and prints a short summary of the hits.

## Features

- Queries the ProxyNova **COMB** breach index and reports both exact matches and entries
  that merely contain the searched value
- Queries **HaveIBeenPwned** with a SHA-1 k-anonymity range request, so the full hash of
  the input is never sent to the API
- Runs both lookups concurrently with a `ThreadPoolExecutor(max_workers=2)`
- Scans every file in the local `wordlists/` folder in parallel (one thread per file, up to
  eight) for a line that is exactly the checked value, and reports every hit with its file name
  and line number. The scan runs after the API calls and stops reading a file at its first hit,
  since one hit already says the value is in that list
- Reads the wordlists as bytes and compares them with both the utf-8 and the latin-1 encodings of
  the input, which is what lets a mixed encoding list be scanned without a
  `UnicodeDecodeError`. A byte order mark in front of the first line is ignored
- Skips the wordlist scan when the folder is missing or holds no files, and reports it as
  `No wordlists available to scan`
- Degrades gracefully when an api call fails (error status, timeout, connection problem or an
  unusable payload): COMB reports `COMB was unavailable at this time, please try again later` and
  HIBP reports `HIBP was unavailable at this time, please try again later`, and the other checks
  still run
- `--no-comb` flag to skip the COMB lookup (HIBP only) and `--offline` flag to skip all network
  calls (the wordlist scan and the local password rules still run)
- Prints a plaintext-safety warning before prompting, since the COMB query sends the input
  to the API unencrypted
- Generates a password with `secrets` (cryptographically secure randomness) when the prompt
  is left empty, following two rules asked of the user: the length (8-64 characters) and
  whether special characters are allowed
- Checks the entered password against local composition rules: at least eight characters,
  at least one number, one capital letter and one special character
- Categorizes the password as `PASS`, `WARNING` or `CRITICAL` according to how many rules
  are broken, and prints a warning for every failed rule
- Asks whether to check another value when the checked one did not pass all checks, i.e. a
  source matched it or a password rule was broken. An api that was unavailable is not counted
  as a failure
- Optionally saves the report to a file and records whether `--no-comb`, `--offline` or
  password generation was used
- Provides `--help` and `--version` flags that exit immediately
- Plain command-line output, no config files and no API keys required
- Offline test suite (`pytest`) covering the match counting, the API requests and the
  command-line behaviour
- GitHub Actions CI running the test suite, pylint and the security checks (bandit, pip-audit,
  detect-secrets and CodeQL) on every push and pull request


## Requirements

- Python 3
- `requests` (see `requirements.txt`)
- `pytest` (also in `requirements.txt`) to run the test suite
- Network access: both checks call live third-party APIs, so results are not deterministic
  (the test suite does not need network access)
- Wordlists are optional: drop your own lists into a `wordlists/` folder next to `main.py`. The
  repository tracks only the placeholder file [wordlists/PLACE_WORDLISTS_HERE!](wordlists/PLACE_WORDLISTS_HERE!)
  and ignores every other file in that folder, so the lists you use never end up in git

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

The wordlist part reads every file directly inside the `wordlists/` folder next to `main.py`.
When that folder is missing or holds no files the section simply reports it and the rest of the
run continues as usual.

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



### Flags:

- `--no-comb` skips the COMB lookup and reports HIBP only.
- `--offline` skips both API calls, so no network access is used. The wordlist scan and the local
  password requirements are still printed.
- `--help` displays script information and the available flags, then exits.
- `--version` prints `FSASProject version 1`, then exits.

Non-interactive run (the script reads the value, the optional file name and the restart answer
from stdin):


## How it works

| Function | Data source | Result |
| --- | --- | --- |
| `checkComb(pass_input)` | `api.proxynova.com/comb` | Number of exact matches and near matches among the returned `lines`, or `(-1, -1)` when the api call failed |
| `checkHIBP(pass_input)` | `api.pwnedpasswords.com/range/<prefix>` | Occurrence count for the input, `0` when absent and `-1` when the api call failed |
| `scanWordlistFile(file_path, pass_input)` | One file in `wordlists/` | At most one hit with the file name, the line number and the line. The file is read as bytes and compared with the utf-8 and latin-1 encodings of the input, and the scan stops at the first hit |
| `scanWordlist(pass_input)` | Every file in `wordlists/` | The hits of all files sorted by file name and line number, scanned with up to eight threads, or `None` when the folder is missing or holds no files |
| `checkPasswordRequirements(pass_input)` | Local check | Minimum-length, number, capital-letter and special-character results with an overall category |
| `print_web_results(comb_matches, no_comb, hibp_matches)` | — | Prints the enabled API result sections, an unavailability note for any failed source and their explanations |
| `print_wordlist_results(wordlist_matches)` | — | Prints the match and file counts and one line per hit, or the note used when no wordlist was scanned |
| `print_password_results(password_requirements)` | — | Prints rule results, the overall category and warnings |
| `parseArguments()` | Command line | The `--offline` and `--no-comb` flags |
| `checkFailed(...)` | Results of the run | `True` when a source matched the value or a password rule was broken |
| `askForRestart()` | User input | Whether the script should check another value |
| `saveReport(save_results, offline, no_comb, generate, results)` | File | Writes the same report to a file instead of to the terminal |
| `main()` | — | Parses arguments, reads the input, runs the checks, prints results, optionally saves a report and repeats the run when the value did not pass all checks |

`checkHIBP` SHA-1 hashes the input and sends only the first 5 hex characters; the returned
range is scanned locally for the remaining suffix.

The two api lookups run concurrently, and the wordlist scan starts after they are done. It is
concurrent over the files instead: one thread per wordlist file, at most eight at a time.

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
| [tests/test_wordlist.py](tests/test_wordlist.py) | `scanWordlistFile` and `scanWordlist` against wordlist files written into a temporary folder: whole-line matching, the first hit per file, byte order marks, CRLF, latin-1 and utf-8 entries, scanning past an illegal byte sequence and the `None` result for a missing or empty `wordlists/` folder |
| [tests/test_cli.py](tests/test_cli.py) | `main()` end to end: prompts, API checks, wordlist output, password output, unavailable-source reporting, save reports, generated-password information, the restart question, `--no-comb`, `--offline`, `--help` and `--version` |

The CLI tests replace `scanWordlist` with a stub, so they never read the `wordlists/` folder of
the repository, and they answer the restart question with `n` unless a test asks for another
answer. The real file scanning is tested in [tests/test_wordlist.py](tests/test_wordlist.py),
which works in a temporary folder.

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
- Wordlists are read as bytes on purpose. Released lists such as `rockyou.txt` mix utf-8 with
  single byte encodings, so a text read raises `UnicodeDecodeError` on the first illegal byte
  sequence (`0xf1` is a valid utf-8 lead byte but not a valid sequence on its own). Matching the
  bytes of the input instead of decoding the whole file keeps every entry comparable, and only a
  matching line is decoded with `errors="replace"` for printing.
- The wordlist scan only looks at the files directly inside `wordlists/`, and only reports the
  first hit in each file, which keeps a large list from being read past the entry that matters.
- Everything lives in a single module, `main.py`, with no packages or build step; the `pytest`
  suite in [tests/](tests/) and the CI workflows in [.github/workflows/](.github/workflows/) are
  the extra tooling.

## License

MIT — see [LICENSE](LICENSE).
