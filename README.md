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
- Plain command-line output, no config files and no API keys required

## Planned features

- **Local wordlist checks**: compare the input against a folder of wordlists (e.g. common
  password lists such as SecLists/rockyou style files) and report in how many lists the
  value appears, so passwords that are only guessable through dictionary attacks are also
  flagged
- **`--offline` mode**: with the wordlist checks in place, the tool can run without network
  access, using only the local wordlists. This is the reason the `--offline` flag already
  exists; it is currently parsed but has no behaviour yet

## Requirements

- Python 3
- `requests` (see `requirements.txt`)
- Network access: both checks call live third-party APIs, so results are not deterministic

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Running

```powershell
python main.py
```

The script prompts for the value to check:

```text
Enter the password, email or username to be checked:
```

Example output:

```text
Check results
------------------------------
COMB exact matches  : 1
COMB close matches  : 4
HIBP occurrences    : 12345
```

Non-interactive run (the value is read from stdin):

```powershell
"password123" | python main.py
```

An `--offline` flag is accepted (`python main.py --offline`), but it is currently only
parsed and has no behaviour yet. It is intended for the planned local wordlist checks, which
would let the script run without network access (see [Planned features](#planned-features)).

## How it works

| Function | Data source | Result |
| --- | --- | --- |
| `checkComb(pass_input)` | `api.proxynova.com/comb` | Number of exact matches and near matches among the returned `lines` |
| `checkHIBP(pass_input)` | `api.pwnedpasswords.com/range/<prefix>` | Occurrence count for the input, or `0` when absent |
| `main()` | — | Parses arguments, reads the input, runs both checks in parallel and prints the table |

`checkHIBP` SHA-1 hashes the input and sends only the first 5 hex characters; the returned
range is scanned locally for the remaining suffix.

## Notes

- The COMB query sends the search term to the API as-is, so avoid checking a password you
  still actively use.
- Everything lives in a single module, `main.py`, with no packages, build step, tests or
  linter configured.

## License

MIT — see [LICENSE](LICENSE).
