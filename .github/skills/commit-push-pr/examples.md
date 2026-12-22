# Filled-in examples

Both examples are real PRs from this repository, trimmed to the parts that matter. Copy their
structure, not their content. Example 1 uses **Authorship**, the default form, which is required
whenever the agent wrote every changed file on the branch. Example 2 uses **AI usage**, the form for
a mixed branch or for a run invoked with `--ai-usage`. The sentence recording that the
`commit-push-pr` skill was used is required in every PR body this skill produces, so it is shown in
both examples even though those PRs predate it.

## Example 1 - documentation-only change (PR #7, branch `docs/agents-start`)

Commit: `Added AGENTS.md with agent guidance` (+ `Co-authored-by: Copilot ...` trailer)

```markdown
# Add AGENTS.md

## Summary

This pull request adds an `AGENTS.md` file to the repository root with project-specific
guidance for AI coding agents: what the project is, how it is structured, how to set it up
and run it, which conventions to follow, and how the git workflow works.

This closes #6

## Changes

- Added `AGENTS.md` containing:
  - A short project overview and a repository layout table.
  - Setup and running instructions (venv, `pip install -r requirements.txt`, `python main.py`,
    the `--offline` flag and the fact that it is currently unused).
  - A description of `checkComb`, `checkHIBP` and `main`, plus the pattern to follow when
    adding new API checks.
  - Coding conventions: parameter type hints, mandatory `timeout` and `raise_for_status()` on
    every request, Google-style docstrings, aligned `print()` output, no secrets, and never
    committing real passwords used for manual testing.
  - Verification instructions and the git workflow.

## Authorship

This file and the commit on this branch were authored by Copilot, with the review and
direction provided by Jontetk. The commit carries the
`Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>` trailer.

This branch, commit and pull request were created with the repository's `commit-push-pr` agent
skill (`.github/skills/commit-push-pr/SKILL.md`).

## Testing

Documentation only, so no code behaviour changed. The documented commands were checked
against the repository: `pip install -r requirements.txt` matches `requirements.txt`, the
described functions and the 30-dash separator in the output match `main.py`, and the
`"password123" | python main.py` run produces the documented output shape.
```

No **Behavior** section (no code change), **Authorship** instead of **AI usage**, and the
`commit-push-pr` skill is recorded at the end of that section.

## Example 2 - code change with flags (PR #10, branch `security/check-comb`)

Commit: `Added comb security notice`

```markdown
# Add COMB plaintext warning and --no-comb flag

## Summary

This pull request makes the COMB check safer and easier to control: it warns the user that
COMB sends the input in plaintext, adds a `--no-comb` flag to skip the COMB check, and makes
the existing `--offline` flag actually skip all network calls. The readme and agent guidance
are updated to match.

## Changes

- Added a plaintext-safety warning printed before the input prompt, warning that COMB sends
  the value to the API unencrypted and that no currently used password should be entered.
- Added a `--no-comb` flag that skips the COMB check and runs HIBP only.
- Made `--offline` skip both API calls (no network access, no results printed).
- COMB results and the COMB explanation are now only printed when the COMB check runs.
- Updated `README.md` and `AGENTS.md` to describe the new flags, the offline behaviour and
  the warning.

## Behavior

The script now:

1. Parses the `--offline` and `--no-comb` flags.
2. Prints a plaintext warning first if the COMB check will run.
3. Prompts for input.
4. Runs the enabled checks concurrently (COMB skipped with `--no-comb`, everything skipped
   with `--offline`).
5. Prints the results for whichever checks ran.

## AI usage

AI was used for:

- Adding the plaintext-safety warning print
- Updating the readme and AGENTS.md

This branch, commit and pull request were created with the repository's `commit-push-pr` agent
skill (`.github/skills/commit-push-pr/SKILL.md`).

## Testing:

The script was tested by running:

- `python main.py` shows the warning and both checks.
- `python main.py --no-comb` skips COMB and reports HIBP only.
- `python main.py --offline` prints no warning and makes no network calls.
```

**Behavior** present, **AI usage** limited to what AI actually did plus the `commit-push-pr` skill
sentence, **Testing** lists the exact commands and their observed results.

## Full command flow for a code change

```powershell
git switch -c feat/offline-mode
"password123" | python main.py          # verify first
git add main.py README.md AGENTS.md
git commit -m "Added offline mode" -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
git push -u origin feat/offline-mode
gh pr create --base main --title "Added offline mode" --body-file "$env:TEMP\pr_body.md"
```
