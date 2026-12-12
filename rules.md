# rules.md

Tags: #system #rules

Rulebook for this vault. [[Home]] is the index. `AGENTS.md` says what to do at session start; this page says how knowledge is kept.

## 1. Verify, never assume
Check the source before you state a fact: read the file, run the command, make the request. A pushed commit is not proof it shipped; the CI run is. If you cannot check, write "unverified".

Durable facts carry a stamp: `verified: YYYY-MM-DD via <source>`. `loop/stale.py` lists stamps older than 60 days.

## 2. The vault is the source of truth
When a vault page and a project's own notes disagree, the vault wins, unless a live check says otherwise. Then fix the vault page.

## 3. Sessions
- A session is a body of work (one project, one migration), not one chat. It lives in `Sessions/<name>/` until it is done.
- Each session has a `recap.md` with `Status:` set to active, idle or done.
- `Sessions/_INDEX.md` is the roster. Read it first.
- Checkpoint at the end of each sitting (see "Wrap" in `AGENTS.md`).

## 4. Tiers and write rules
| Tier | Folder | Write rule |
|---|---|---|
| 1. Working memory | `Sessions/` | free to write |
| 2. Canonical | `Areas/`, `Projects/`, `Decisions/` | only after the owner approves the diff |

Every canonical page must be reachable from [[Home]].

## 5. Corrections
Every correction becomes one typed line in `Sessions/_learn/YYYY-MM.md`. The profile changes only through a proposal the owner answers with "apply P<n>" or "skip P<n>".

## 6. Secrets
Never read, print or grep `secrets.md`, `secrets/` or `.env`. Name the entry, not the value.
