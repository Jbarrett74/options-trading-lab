# The dashboard, "Trading desk, live"

The user's own page. The request, 2026-12-27: "Make me an interactive dashboard so when you're delegating all these things and all these trades, I can see what you're actually fucking doing." It shows the open trades, gamma, delta and theta charts, the morning's equilibrium prices, every tested rule, and what each helper was asked and found. Private to the user. Find it with list_artifacts by its title. Its id and link stay out of this public repo.

## What is live and what is saved

| On the page | Where it comes from | How fresh |
|---|---|---|
| Open trades, sell orders, SPY options and prices now | the page asks Robinhood itself, with the user's access and eight tools that only read | live, while the page is open |
| What Claude is doing | rows Claude writes, collection data/desk/work | live |
| Claude's calls | data/desk/verdicts, one document for each part | when Claude writes them |
| Saved mornings, SPY prices, tests, ideas, closed trades, the 21-year test | dashboard/data/*.json, made by build.py from this repo | the last refresh |
| Helper log up to Dec 27 | a file on the page, made from the chat log, private, not in this repo | does not change |

## A row for every job and every helper

The user wants to see the work while it happens. Write the row with db_write when the job starts, and finish it when it ends. Several rows fit in one call.

- Path: data/desk/work/YYYYMMDD-HHMM-word, in UTC.
- Start: `at` (UTC, like 2026-12-28T05:45:00Z), `who`, `asked` (the job in plain words, one line), `status` "running".
- End: `status` "done", `found` (the answer in one or two plain sentences), `steps` (tool calls, if known), and `outcome`: built, no_edge, mistake (caught one of Claude's), data, research, stopped or confirmed.
- `who`: Claude, Testing agent, Source checker, Research agent, Gamma agent or Web reader.
- Never in a row: balances, cash, names, agent ids, or anything about the investing account.

## Claude's calls

They say the same as STATUS.md. Change both in the same turn. Round the dollars, because the card beside a call shows the live number.

- Documents now: crwv, iwm, money, spy, morning, tests and strategy. The last one says where the open trades break the plan right now, so change it when a trade opens or closes. One for each open trade comes and goes with the trade.
- Fields: `place` (order on the page), `part` (its title), `verdict` (a few words), `why`, `sure` (Certain, Likely or Uncertain), `at` (UTC).
- A call on a trade also has `trade` as SYMBOL-EXPIRY, like CRWV-2027-02-19, and `until` if the day to decide is not the usual last sale day. The IWM spread has 2027-01-14. Without it the card says 1/12.
- Change one with op "merge", so the other fields stay.

## Refresh, at the end of each daily run

Do this before the save, so the save holds the note of what went up.

1. `python3 dashboard/build.py`. It stops when a new test is not described yet, and says what to add: a plain name in test_names.py, a new kind in KINDS, or for a score of 3 or more the reason it broke in WHY (both in build.py).
2. `node dashboard/check_math.js`: the page's own arithmetic has to match the gamma log on every saved morning.
3. `python3 dashboard/pack.py stale` names the files the page does not have yet. Upload those from dashboard/data with upload_asset, all in one call. Leave the old ones there.
4. `python3 dashboard/pack.py data NAME=/_blob/ID ...` with the ids that came back. NAME is the file name without .json. It writes one small document for each file to dashboard/private/out, prints the paths, and notes in uploaded.json what went up.
5. db_list on the collection "datasets" for the versions, then db_write_files with op "set" and each `ifVersion`. If that write fails, the page still has the old file: do it again.
6. Calls and rows with db_write.

A change to the page itself, in dashboard/page: `python3 dashboard/pack.py page`, then step 5 with the "files" documents that changed. It also writes the live sources and the settings (datasets/..., dash/...), which only go up when pack.py itself changed.

tools/save_work.py also rebuilds the data and says if the page is missing something. tests/test_dashboard.py stops an order tool, an account number or a page id from getting in, and a tested rule without a plain name.

## Good to know

- The Strategy tab is plain text in index.html (user, 2026-12-31: "what is my strategy lay it out for me on the trading desk"). Its source is paper_trading/real_rules.md: when a rule changes there, change the tab in the same turn.
- spy_mornings.json grows by about 77 KB a morning, so it reaches 2 MB in late January. If the page gets slow on a phone, build.py has to keep fewer mornings of single options. It cannot do that yet.
- The open estimate and the what-if prices are the standard option formula with today's volatility held still. They are estimates and the page says so.
- old_ledger/ holds an earlier page, "Options Desk Ledger", kept from 11/26 to 12/11. Out of date.
