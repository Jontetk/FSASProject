# Add <short description of what the PR adds>

## Summary

This pull request <adds/changes/fixes> <one or two sentences describing the change and why it is
made>.

<!-- Optional: add when the PR closes or answers an issue -->
Closes #<issue number>

<!-- Describe the final state of each file relative to main (git diff main...HEAD). Never mention
work that only existed inside this branch: intermediate commits, files renamed mid-branch, or values
that were written and then corrected before the PR - none of it was ever on main. -->
## Changes

- <Added/Updated/Removed> <file or feature>:
  - <detail of that change>
  - <detail of that change>
- <Added/Updated/Removed> <next file or feature>

<!-- Optional: only for code changes that change how the script runs. Delete otherwise. -->
## Behavior

The script now:

1. <first step of the runtime flow>
2. <next step>
3. <next step>

<!-- Required for every PR created by this skill. Authorship below is the default form and is
required when the agent wrote every changed file on the branch. Use the AI usage alternative for a
mixed branch, or when the skill was invoked with --ai-usage. -->
## Authorship

The files on this branch and its commit were authored by Copilot, with the review and direction
provided by Jontetk. The commit carries the
`Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>` trailer.

This branch, commit and pull request were created with the repository's `commit-push-pr` agent
skill (`.github/skills/commit-push-pr/SKILL.md`).

<!-- Alternative form for a mixed branch where AI wrote only part of the change (used in #10):
## AI usage

AI was used for:

- <what AI did, e.g. "Adding the plaintext-safety warning print">
- <what AI did, e.g. "Updating the readme and AGENTS.md">

This branch, commit and pull request were created with the repository's `commit-push-pr` agent
skill (`.github/skills/commit-push-pr/SKILL.md`).
-->

## Testing

<For code changes: the commands actually run and what each showed>

- `python main.py` <what it showed>
- `python main.py --<flag>` <what it showed>

<For documentation-only changes: state that no code behaviour changed and what was cross-checked,
for example:>

Documentation only, so no code behaviour changed: `main.py` and `requirements.txt` are untouched.
The documented commands were checked against the repository, and `"password123" | python main.py`
produces the documented output shape.
