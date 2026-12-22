---
name: commit-push-pr
description: Commit the current changes, push the topic branch and open a pull request into main using this project's branch, commit message and PR body conventions. Use when asked to commit, push, "PR it", open/create a PR, hand finished changes to review, or close an issue with a PR.
argument-hint: "[what changed] [issue to close]"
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

## Before committing

1. Confirm the change is complete and verified. This repository has no test suite or CI, so run
   the script end to end (see [AGENTS.md](../../../AGENTS.md)):

   ```powershell
   "password123" | python main.py
   ```

   Documentation-only changes need no run; instead check that documented commands, function names
   and output shapes still match `main.py` and `requirements.txt`.
2. Check what is modified and stage only the intended files. Never commit `.venv/`,
   `__pycache__/`, scratch files, or real passwords/personal data used for manual tests.
3. Never put secrets or API keys in the commit - none of the APIs used here need any.
4. If the work closes or answers an existing issue, note the issue number for `Closes #N`.

## 1. Branch

Default branch is `main`; never commit to it. Work on a topic branch named
`<type>/<short-kebab-name>`:

| Type | Use for | Example |
| --- | --- | --- |
| `feat/` | new behaviour, flags, checks | `feat/offline-mode` |
| `fix/` | bug fixes | `fix/hibp-range-parse` |
| `docs/` | README, AGENTS.md, vision.md, comments | `docs/agents-start` |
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

- **Summary** - 1-3 sentences in prose: what the PR adds/changes and why. Put `Closes #N` /
  `This closes #6` here when an issue is involved.
- **Changes** - bullet list of what changed, one bullet per user-visible or file-level change,
  sub-bullets for details inside one file. It must match the diff.
- **Behavior** - only for code changes that alter how the script runs. Numbered list of the runtime
  flow, as in #2 and #10 ("The script now: 1. Parses ... 2. Prints ...").
- **AI usage** - required whenever AI/agent generated part of the change, and always required for a
  PR created by this skill. List honestly what AI was used for (code, docs, refactoring). For a
  fully agent-authored branch you may instead use the **Authorship** wording from #7: file and
  commit authored by Copilot, review and direction by Jontetk, commit carries the `Co-authored-by`
  trailer. In both forms, close the section with the fixed sentence saying the branch, commit and
  pull request were created with the repository's `commit-push-pr` agent skill
  (`.github/skills/commit-push-pr/SKILL.md`) - include it even when the code itself was written by
  the user and the skill only did the git/PR steps. If AI wrote none of the change, keep the section
  but replace the bullets with a sentence saying the code was written by Jontetk and only the
  branching, commit, push and PR steps were automated.
- **Testing** - the commands actually run and what they showed, e.g.
  `python main.py --no-comb` skips COMB and reports HIBP only. For docs-only changes, say so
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

- [ ] Change verified (script run, or docs cross-checked against the code)
- [ ] On a `<type>/<short-name>` branch, not `main`
- [ ] Only intended files staged; no venv, cache, secrets or real credentials
- [ ] Commit message is a short past-tense summary, plus `Co-authored-by` trailer when agent-authored
- [ ] Body from [pr-template.md](./pr-template.md), inapplicable sections removed
- [ ] `Closes #N` present when an issue is involved
- [ ] AI usage/Authorship section is honest and specific, and states that the `commit-push-pr` skill was used
- [ ] Testing section lists commands actually run
- [ ] PR opened against `main`, not merged
