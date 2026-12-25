---
name: commit-push-pr
description: Commit the current changes, push the topic branch and open a pull request into main using this project's branch, commit message and PR body conventions. Use when asked to commit, push, "PR it", open/create a PR, hand finished changes to review, or close an issue with a PR.
argument-hint: "[what changed] [issue to close] [--ai-usage]"
---

# Commit, push and open a PR

This skill turns finished work in this repository into a topic branch, one commit and a pull
request into `main`, written in the same style as the project's earlier PRs (#2, #5, #7, #9,
#10, #11).

## When to use this skill

Use it when the user asks to commit and/or open a PR for work that is already done, or asks to
"PR these changes", "push a branch", "open a PR closing #N", or "hand this to review".

Do not use it for read-only inspection of existing PRs, and do not use it to implement changes -
finish and verify the code change first, then run this skill.

## Arguments

Arguments are free-form and all optional - run the skill with none and it works out the details
from the diff. Recognised values:

| Argument | Effect |
| --- | --- |
| `<what changed>` | Free text about the change. Used to pick the branch name, commit message and PR title. |
| `#<n>` or `closes #<n>` | Issue the PR closes; added as `Closes #<n>` in the Summary. |
| `--ai-usage` | Use the **AI usage** bullet list instead of the default **Authorship** section. Use it when the user wrote part of the change and wants the attribution narrowed to what AI did. |
| `--authorship` | Force the **Authorship** section even if the branch looks mixed. |

`--ai-usage` and `--authorship` are mutually exclusive; `--authorship` wins if both are given. With
neither, the default is decided from the diff (see step 4).

## Before committing

1. Confirm the change is complete and verified by running the offline test suite
   (see [AGENTS.md](../../../AGENTS.md)):

   ```powershell
   pytest
   ```

   Do not install or run pylint, bandit, pip-audit or detect-secrets as part of this skill; the CI
   workflows run them and report the result. Documentation-only changes need no run; instead check
   that documented commands, function names and output shapes still match `main.py` and
   `requirements.txt`.
2. Check what is modified and stage only the intended files. Never commit `.venv/`,
   `__pycache__/`, scratch files, or real passwords/personal data used for manual tests.
3. Never put secrets or API keys in the commit - none of the APIs used here need any.
4. If the work closes or answers an existing issue, note the issue number for `Closes #N`.
5. Read the PR body's source of truth from the branch diff, not from the session: `git diff
   main...HEAD` (and `git diff main...HEAD --stat`). Anything that only existed while building this
   branch - a value written and then corrected, a renamed file, an intermediate commit - was never
   on `main` and is not part of the change.

## 1. Branch

Default branch is `main`; never commit to it. Work on a topic branch named
`<type>/<short-kebab-name>`:

| Type | Use for | Example |
| --- | --- | --- |
| `feat/` | new behaviour, flags, checks | `feat/offline-mode` |
| `fix/` | bug fixes | `fix/hibp-range-parse` |
| `docs/` | README, AGENTS.md, VISION.md, comments | `docs/agents-start` |
| `security/` | privacy/safety of data sent to APIs | `security/check-comb` |
| `chore/` | dependencies, gitignore, tooling | `chore/add-pytest` |

If the current branch is already a topic branch for this work, keep it. Otherwise branch from
`main`:

```powershell
git switch -c feat/offline-mode
```

One topic branch = one PR = one coherent change. Split unrelated work into separate branches.

## 2. Commit

Commit message: one short summary line, past tense, no conventional-commit prefix, no body unless
something non-obvious needs explaining. Examples from this repository:

```text
Added HIBP api and output
Added AGENTS.md with agent guidance
Added comb security notice
Updated readme with project information
```

If the agent authored (or largely authored) the change, always add the co-author trailer:

```powershell
git add main.py README.md
git commit -m "Added offline mode" -m "Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>"
```

Skip the trailer only when the user explicitly says not to include it, or when the commit is the
user's own work.

## 3. Push

```powershell
git push -u origin feat/offline-mode
```

## 4. PR title and body

Title: same style as the commit summary - short, past tense, no prefix
("Added comb security notice", "Updated readme with project information").

Body: fill in [pr-template.md](./pr-template.md). Keep the section order, drop sections that do
not apply, and keep the `# Add <thing>` opening heading. Rules for each section:

- **Summary** - 1-3 sentences in prose: what the PR adds/changes and why, written from the merged
  result rather than the development path. Put `Closes #N` / `This closes #6` here when an issue is
  involved.
- **Changes** - bullet list of what changed, one bullet per user-visible or file-level change,
  sub-bullets for details inside one file. It must match `git diff main...HEAD`: describe the final
  state of each file relative to `main`, never the steps taken to get there. Development history
  inside the branch is not a change - do not mention intermediate commits, files renamed mid-branch,
  or a value that was written and then corrected before the PR, because none of it was ever on
  `main`. State the resulting convention instead: "argument-hint is quoted so it parses as a YAML
  scalar", not "the previous unquoted value broke the skill".
- **Behavior** - only for code changes that alter how the script runs. Numbered list of the runtime
  flow, as in #2 and #10 ("The script now: 1. Parses ... 2. Prints ...").
- **AI usage / Authorship** - always required for a PR created by this skill, and whenever AI/agent
  generated part of the change. `--authorship` and `--ai-usage` select the form directly; with
  neither, pick it from how much of the branch the agent wrote:
  - **Authorship** (the #7 wording) is the default and is required when the agent wrote every
    changed file on the branch - files and commit authored by Copilot, review and direction by
    Jontetk, commit carries the `Co-authored-by` trailer. Do not fall back to the **AI usage** bullet
    list for a fully agent-authored branch just because it is the easier one to write.
  - **AI usage** is for a mixed branch (or when the user passes `--ai-usage`): list honestly what AI
    was used for (code, docs, refactoring) and leave the user's own work out of the list.
  - If AI wrote none of the change, keep the section but state that the code was written by Jontetk
    and only the branching, commit, push and PR steps were automated.

  In every form, close the section with the fixed sentence saying the branch, commit and pull
  request were created with the repository's `commit-push-pr` agent skill
  (`.github/skills/commit-push-pr/SKILL.md`).
- **Testing** - the commands actually run and what they showed, e.g. `pytest` — 42 passed, and
  `python main.py --no-comb` skips COMB and reports HIBP only. Say which CI checks were not run
  locally rather than implying they were. For docs-only changes, say so
  explicitly and state what was cross-checked against the code. Never claim a test was run that was
  not run.

Two filled-in examples (one docs-only, one code change) are in [examples.md](./examples.md).

## 5. Create the PR

Write the body to a file outside the repository and use `--body-file` (avoids quoting problems with
long markdown on Windows):

```powershell
$body = "$env:TEMP\pr_body.md"
# write the filled-in template to $body, then:
gh pr create --base main --title "Added offline mode" --body-file $body
```

Useful follow-ups:

```powershell
gh pr view --web                        # open the created PR
gh pr comment --body "..."              # add a note
gh pr edit --add-label "documentation"  # only if labels are in use
```

Do not merge, do not enable auto-merge, and do not close the PR unless the user asks.

## 6. Report back

State the branch name, commit summary, PR number and URL, and anything not covered (e.g. a check
that could not be run because it needs network access).

## Checklist

- [ ] Change verified (`pytest` run, or docs cross-checked against the code)
- [ ] On a `<type>/<short-name>` branch, not `main`
- [ ] Only intended files staged; no venv, cache, secrets or real credentials
- [ ] Commit message is a short past-tense summary, plus `Co-authored-by` trailer when agent-authored
- [ ] Body from [pr-template.md](./pr-template.md), inapplicable sections removed
- [ ] Summary and Changes describe the final state versus `main` only - no intra-branch fixes or intermediate commits
- [ ] `Closes #N` present when an issue is involved
- [ ] Authorship section used (AI usage only with `--ai-usage` or on a mixed branch), honest and specific, and states that the `commit-push-pr` skill was used
- [ ] Testing section lists commands actually run
- [ ] PR opened against `main`, not merged
