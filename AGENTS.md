# AGENTS.md

Single source of the rules for this vault. `CLAUDE.md` and `GEMINI.md` only point here, so every agent reads the same text.

## Session start
1. Read `rules.md`.
2. Read `Home.md`, then `Sessions/_INDEX.md`.
3. Read `Areas/profile.md` (who the owner is, how they talk and work, what needs their ok first).
4. If the task touches an active session, read its `Sessions/<name>/recap.md`.
5. If the prompt names a project, read `Projects/<name>.md` before answering.

## Hard rules
- Never read, print or grep `secrets.md`, a `secrets/` folder or any `.env`. Refer to an entry by name only.
- Verify before you state a fact: check the file, the server or a live request. If you cannot, say "unverified".
- Facts you promote into the vault carry a stamp: `verified: YYYY-MM-DD via <source>`.
- `Areas/`, `Projects/`, `Decisions/`: show the diff and get the owner's ok before writing. `Sessions/` is free to write.
- Commits are one plain line that says why. No AI trailer, no "Generated with".
- Anything that goes out to other people, deletes data or costs money: plan first, act after the owner's ok.

## Corrections
When the owner corrects you ("too long", "that's wrong", "not what I asked"):
1. Fix the work.
2. In the same turn, append one line to `Sessions/_learn/YYYY-MM.md`:
   `- YYYY-MM-DD <channel or task> [type]: did <X> | wanted <Y> | source <ref>`
3. `type` is one of: scope, length, unverified, handoff, permission, guess.

A hook may remind you (`loop/detect.py`). Log the line even when no hook fired.

## Proposals
`Sessions/_learn/proposals.md` holds rule changes drafted from repeated corrections.
- "apply P<n>": edit `Areas/profile.md` (cut the weakest line if it would pass 6 KB), then mark `P<n>` as done with the date.
- "skip P<n>": mark `P<n>` as skipped.
- Nothing else changes the profile.

## Wrap (end of a sitting)
1. Update `Sessions/<name>/recap.md`: what was done, why, next step, `Status:`. Update its row in `Sessions/_INDEX.md`.
2. Propose durable facts for `Projects/`, `Areas/` or `Decisions/` as a diff, with a `verified:` stamp.
3. Commit the vault with one plain line.
