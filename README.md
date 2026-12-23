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
- `--no-comb` flag to skip the COMB lookup (HIBP only) and `--offline` flag to skip all
  network calls
- Prints a plaintext-safety warning before prompting, since the COMB query sends the input
  to the API unencrypted
- Plain command-line output, no config files and no API keys required
- Offline test suite (`pytest`) covering the match counting, the API requests and the
  command-line behaviour

## Planned features

- **Local wordlist checks**: compare the input against a folder of wordlists (e.g. common
  password lists such as SecLists/rockyou style files) and report in how many lists the
  value appears, so passwords that are only guessable through dictionary attacks are also
  flagged
- **`--offline` mode**: the flag now skips both API calls, so no network access is used and
  no results are printed. The planned local wordlist checks above would give it something to
  report offline; until then `--offline` simply disables all remote lookups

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
```

Before prompting, the script prints a warning that the COMB check sends the input to the API
in plaintext, so do not enter a password you currently use. The warning only appears when
COMB will actually run (i.e. neither `--offline` nor `--no-comb` is set).

### The script prompts for the value to check:

```text
Enter the password, email or username to be checked:
```

### Example output:

```text
Check results
------------------------------
COMB exact matches  : 1
COMB close matches  : 4
HIBP occurrences    : 12345
```

### Flags:

- `--no-comb` skips the COMB lookup and reports HIBP only.
- `--offline` skips both API calls, so no network access is used and no results are printed.
  It is intended for the planned local wordlist checks (see [Planned features](#planned-features)).

Non-interactive run (the value is read from stdin):

```powershell
"password123" | python main.py
```

## How it works

| Function | Data source | Result |
| --- | --- | --- |
| `checkComb(pass_input)` | `api.proxynova.com/comb` | Number of exact matches and near matches among the returned `lines` |
| `checkHIBP(pass_input)` | `api.pwnedpasswords.com/range/<prefix>` | Occurrence count for the input, or `0` when absent |
| `main()` | — | Parses arguments, reads the input, runs the enabled checks in parallel (`--no-comb` skips COMB, `--offline` skips both) and prints the table |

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
| [tests/test_comb.py](tests/test_comb.py) | `checkComb` with canned `lines` payloads: exact/close counting and the request it makes (params, timeout, error handling) |
| [tests/test_hibp.py](tests/test_hibp.py) | `checkHIBP` with canned range bodies: found/absent suffix, blank lines, and the k-anonymity request (only the 5 character hash prefix is sent) |
| [tests/test_cli.py](tests/test_cli.py) | `main()` end to end: prompt text, plaintext warning, `--no-comb`, `--offline` and the printed result table |

## Notes

- The COMB query sends the search term to the API in plaintext, so avoid checking a password
  you still actively use. The script warns about this before prompting; pass `--no-comb` or
  `--offline` to skip the COMB lookup entirely.
- Everything lives in a single module, `main.py`, with no packages, build step or linter
  configured; the `pytest` suite in [tests/](tests/) is the only extra tooling.

## License

MIT — see [LICENSE](LICENSE).
