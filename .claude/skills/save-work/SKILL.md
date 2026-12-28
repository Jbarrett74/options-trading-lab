---
name: save-work
description: "Saves finished work in this repo: raw pulls, tests, privacy scan, commit, push, desk page. Use at the end of every task that changed a file or pulled prices, and when the user says save, commit or push. Not for bringing the trade ledger up to date (my-trades does that first, then this)."
argument-hint: "[what changed]"
---

# Save the work

The container is thrown away after a while, so work that is not on GitHub is lost. The repo is public, so nothing private may go with it.

## Steps

1. **Is it written where it belongs?** A new trade or advice on one: STATUS.md section 2, in the same turn. A fill: paper_trading/real_trades.csv and scorecard.md. A test: the registry. A decision or a rule: the user's words and the date. Old lines out of STATUS.md go to docs/status_history.md.
2. **Read the diff** with `git status --short` and `git diff`. The scan cannot know names, so look for them, and for account values, cash, where the user lives, and anything about the investing account.
3. **The dashboard**, the user's page "Trading desk, live" (list_artifacts): finish this job's row, change a call if the advice changed, and send the data files it does not have yet. The steps are in dashboard/README.md.
4. **Save.** Name the files, and pass the commit lines your session's instructions ask for:

   `python3 tools/save_work.py -m "What changed" --trailer "..." --trailer "..." FILE FILE`

   It saves the raw pulls, rebuilds the dashboard's data, runs every test at once, runs the privacy scan, commits, pushes and compares GitHub with here. A check that fails stops it with nothing committed: fix the cause and run it again. If only the push fails, the work is committed here and NOT on GitHub, and the last line says so. `--check` does everything but the commit.
5. **Read its last line.** Only "saved." means saved. Then look at the "NOT SAVED" list above it, and at the dashboard line.
6. **The notes page**, the user's artifact with a title ending in "desk", document meta/status: read it with db_get, then write only the fields that changed (headline, note, open_risk, updated) with the version you read. Use the real time. Private notes go there and nowhere else.

## Traps

- Never put a model name in a file or a commit message, except in the commit lines your instructions give you.
- Never force a push. If GitHub has something newer, pull it, look at it, then save again.
- If STATUS.md is over its cap the test fails. Move a finished item out, do not squeeze words.
- A failed test is reported to the user with its message, not worked around.
