# Add <short description of what the PR adds>

## Summary

This pull request <adds/changes/fixes> <one or two sentences describing the change and why it is
made>.

<!-- Optional: add when the PR closes or answers an issue -->
Closes #<issue number>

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

<!-- Required whenever AI generated part of the change, or whenever this skill was used to
create the branch/commit/PR. Pick ONE of the two forms below. -->
## AI usage

AI was used for:

- <what AI did, e.g. "Adding the plaintext-safety warning print">
- <what AI did, e.g. "Updating the readme and AGENTS.md">

This branch, commit and pull request were created with the repository's `commit-push-pr` agent
skill (`.github/skills/commit-push-pr/SKILL.md`).

<!-- Alternative form for a fully agent-authored branch (used in #7):
## Authorship

This file and the commit on this branch were authored by Copilot, with the review and direction
provided by Jontetk. The commit carries the
`Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>` trailer.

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
