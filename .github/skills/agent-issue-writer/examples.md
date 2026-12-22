# Filled-in examples

Both examples follow real issues from this repository (#6 and #8), trimmed to the parts that matter.
Copy their structure, not their content. The closing attribution sentence is required in every issue
this skill creates, so it is shown in both examples even though the issues they are modelled on
predate the skill.

## Example 1 - planned feature / missing capability (like #6 and #13)

Title: `Missing local wordlist checks`

```markdown
## Description

The script only reports exposure that is already recorded in the two remote breach APIs. A password
that is not in any breach database but is a common dictionary word is reported as unexposed, even
though it is trivially guessable.

There is currently no local check of any kind: `--offline` skips both API calls and prints no
results at all.

## Expected Behavior

The script should also compare the input against local wordlists and report in how many lists the
value appears, independently of the two API lookups.

## Proposed Solution

- Add a `checkWordlists(pass_input: str)` function that scans a folder of wordlist files and returns
  the number of lists containing the value.
- Read the wordlist folder from a `--wordlists <path>` argument, defaulting to a `wordlists/` folder
  in the repository root.
- Add the new check to the executor in `main()` and to the printed results table, guarded by the
  existing `offline` condition so `--offline` still disables it.
- Document the new flag and the expected folder layout in `README.md` and `AGENTS.md`.

## Why Is This Important?

- Dictionary-attack candidates are currently indistinguishable from strong passwords in the output.
- It gives `--offline` something to report instead of printing nothing.
- The result does not depend on network access or on the availability of the third-party APIs.

## Acceptance Criteria

- [ ] A local wordlist check exists and runs alongside the API checks.
- [ ] The number of lists containing the value is reported in the results table.
- [ ] The wordlist folder is configurable and documented.
- [ ] `--offline` still performs no network calls.

---

This issue was created with the repository's `agent-issue-writer` agent skill
(`.github/skills/agent-issue-writer/SKILL.md`).
```

Five of the six sections used: it is a gap in the project, so `Proposed Solution`,
`Why Is This Important?` and `Acceptance Criteria` all carry content. No `Current Behaviour` section -
there is no command to reproduce, the capability is simply absent.

## Example 2 - short confusing-output bug in Swedish (like #8)

Title: `Otydlig information i resultatutskriften`

````markdown
## Beskrivning

När man kör skriptet skrivs tre siffror ut utan någon förklaring av vad de betyder.

## Nuvarande beteende

```text
"password123" | python main.py

Check results
------------------------------
COMB exact matches  : 0
COMB close matches  : 15
HIBP occurrences    : 2266677
```

Det som är otydligt:

- `COMB close matches` är begränsat av `limit=15` i förfrågan, så det ser ut som ett totalantal
  trots att det bara är antalet hämtade rader som innehåller indatan.
- Det finns ingen förklaring till att HIBP-rapporten bygger på en SHA-1-hash av indatan.

## Förväntat beteende

Resultattabellen ska vara självförklarande: tydliga etiketter och en kort förklaring efter tabellen
av vad varje siffra betyder.

---

This issue was created with the repository's `agent-issue-writer` agent skill
(`.github/skills/agent-issue-writer/SKILL.md`).
````

A small clarity bug: no `Proposed Solution`, no `Acceptance Criteria`, no `Why Is This Important?`,
because there would be nothing to say in them. `Current Behaviour` is present because the confusing
output is quoted exactly as #8 quoted it - the `limit: 15` parameter in `checkComb` is what caps the
close-match count. The body is in Swedish because the report was.

## Full command flow

```powershell
gh issue list --state all --limit 30      # check for a duplicate first
$body = "$env:TEMP\issue_body.md"
# write the filled-in issue-template.md to $body, then:
gh issue create --title "Missing local wordlist checks" --body-file $body
```
