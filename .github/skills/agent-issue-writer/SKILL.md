---
name: agent-issue-writer
description: "Turn a problem, bug report, idea or TODO into a well-structured GitHub issue in this project's style, adapting the sections to the input and always recording in the issue body that the skill wrote it. Use when: asked to file, open, create or log an issue, write up a bug, turn a TODO or planned feature into an issue, or capture a problem found while working."
argument-hint: "[problem or TODO to file] [--dry-run] [--label <name>]"
---

# Agent Issue Writer

This skill turns a rough problem description, bug report, idea or TODO into a GitHub issue in the
style of this repository's existing issues (#3, #4, #6, #8, #13): a short problem-shaped title, a
body built from `##` sections that fit the input, and a closing line stating that the
`agent-issue-writer` skill created it.

## When to use this skill

Use it when the user asks to "open an issue", "file this bug", "log this as an issue",
"turn this TODO into an issue", or asks to capture a problem the agent just found while working.

Do not use it to write pull requests (use the `commit-push-pr` skill), to implement the change the
issue describes, to comment on or close an existing issue, or to answer a question. If the user asks
for both a fix and an issue, write the issue first, then do the code change.

## Arguments

Arguments are free-form and all optional - run the skill with none and it works out the details
from what the user described. Recognised values:

| Argument | Effect |
| --- | --- |
| `<problem or TODO>` | Free text describing the problem, bug, idea or TODO. Used to pick the title, the sections and the body content. |
| `--dry-run` | Print the finished issue body and do not create the issue. Use it when the user wants to read the issue before it is filed. |
| `--label <name>` | Add a label (e.g. `--label bug`). Labels are otherwise left off, because this project's issues do not currently use them. |

## Before writing

1. **Look for an existing issue first.** Search the open and closed issues and PRs; if the same
   problem is already reported, point at that number instead of filing a duplicate:

   ```powershell
   gh issue list --state all --limit 30
   gh search issues --repo Jontetk/FSASProject "<keyword>"
   ```

2. **Ground the issue in the repository.** Read the code, `README.md` and `AGENTS.md` that the
   report concerns before writing. Use the real function names, flags, file paths and output the
   repository actually has. Never invent a flag, a file or a number, and never describe behaviour
   you have not read or run.

3. **Reproduce bugs.** For a bug, run the exact command first and quote the real output in the
   issue. If it cannot be reproduced, say so in the issue instead of guessing at a cause.

4. **Never put real secrets or personal data in an issue.** Use an obvious example value such as
   `password123` in reproduction steps; do not include real passwords, emails or usernames.

5. **Match the language of the request.** Most issues here are English (#3, #6, #13), but the
   project also has Swedish ones (#4, #8, #9). Write the issue in the language the user wrote in.

## 1. Title

A title names the problem, not the fix: a short noun phrase, not a past-tense change summary
(that style belongs to commits and PR titles).

```text
Missing AGENTS.md File in Repository
Missing Agent Issue Writer Skill
Otydlig information i resultatutskriften
Lösenord skickas i klartext till api.proxynova.com
```

## 2. Sections

Fill in [issue-template.md](./issue-template.md). The body starts at `## Description` - issues have
no `#` heading, the issue title is already the heading. Keep the sections in the order below and
**drop any section that has nothing to say**; a short issue with three sections is better than a
long one with filler.

| Section | Use for |
| --- | --- |
| `## Description` | Almost always. What is wrong or missing today, and what that means in practice. 2-4 sentences. |
| `## Current Behaviour` / `## Reproduction` | Bugs and confusing output only. The exact command plus the real output in a fenced `text` block. |
| `## Expected Behavior` | Almost always. How it should behave afterwards, written so a reviewer can check it. |
| `## Proposed Solution` | Feature, gap and TODO issues. Concrete bullets: which files, flags or functions to add or change. |
| `## Why Is This Important?` | Only when the value of the change is not obvious from the description. |
| `## Acceptance Criteria` | Feature, gap and TODO issues. `- [ ]` list, one checkable result per item. |

Rules that keep the issues consistent:

- One problem per issue. Unrelated observations become separate issues.
- When the issue is written in another language, translate the headings too (`## Beskrivning`,
  `## Förväntat beteende`), keeping the same order and meaning.
- `Description` states facts about the current repository; `Expected Behavior` states the target
  state; `Proposed Solution` is a suggestion, not a decided implementation.
- Acceptance criteria are verifiable statements ("`--no-comb` skips the COMB check"), not vague
  goals ("improve the output").
- Keep code snippets short: the command, the output, or the few lines being discussed.

## 3. Attribution (required)

Every issue body this skill produces ends with this fixed sentence, after the last section:

```text
---

This issue was created with the repository's `agent-issue-writer` agent skill
(`.github/skills/agent-issue-writer/SKILL.md`).
```

Never omit or reword it - it is how skill-generated issues are recognisable in this project. If the
user rewrites most of the body afterwards, keep the sentence anyway: it records that the issue was
drafted through this skill.

## 4. Create the issue

Write the body to a file outside the repository and use `--body-file` (avoids quoting problems with
long markdown on Windows):

```powershell
$body = "$env:TEMP\issue_body.md"
# write the filled-in template to $body, then:
gh issue create --title "Missing Agent Issue Writer Skill" --body-file $body
# with a label, only when asked:
gh issue create --title "..." --body-file $body --label bug
```

With `--dry-run`, print the body instead and stop there. Do not assign anyone, add a milestone,
close the issue, or open a PR for it unless the user asks.

## 5. Report back

State the issue number and URL, which sections were used and which were left out (and why), and
anything in the issue that could not be verified (for example a bug that needs network access to
reproduce).

## Checklist

- [ ] Searched the existing issues/PRs first; no duplicate filed
- [ ] Every claim checked against the code or an actual run; no invented flags, files or numbers
- [ ] Bugs include the exact command and the real output
- [ ] Sections fit the input; no empty or filler sections
- [ ] Title is a short problem statement, not a past-tense change summary
- [ ] Written in the language the user used
- [ ] No real passwords, emails, usernames or secrets in the body
- [ ] Closing attribution sentence present and unedited
- [ ] Issue created with `--body-file`; not labelled, assigned or closed unless asked
