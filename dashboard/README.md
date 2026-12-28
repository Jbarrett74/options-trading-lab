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

They say the same as STATUS.md. Change both in the same turn. Round the dollars, because the card beside a call shows the live number. A call on a trade has `trade` as SYMBOL-EXPIRY, like CRWV-2027-02-19. Take it off once the trade is closed.

## Refresh, at the end of each daily run

1. tools/save_work.py rebuilds dashboard/data and prints the files that changed. By hand: `python3 dashboard/build.py`. A new test code needs a plain name in test_names.py first.
2. `node dashboard/check_math.js`: the page's own arithmetic has to match the gamma log on every saved morning.
3. Upload the changed files with upload_asset. Leave the old ones there.
4. `python3 dashboard/pack.py data NAME=/_blob/ID ...` with the ids that came back. It writes small documents to dashboard/private/out and prints their paths.
5. db_list on "datasets" for the versions, then db_write_files with op "set" and each `ifVersion`.
6. Calls and rows with db_write.

A change to the page itself, in dashboard/page: `python3 dashboard/pack.py page`, then step 5 for the "files" collection. tests/test_dashboard.py stops an order tool, an account number or a page id from getting in.

## Good to know

- spy_mornings.json grows by about 75 KB a morning. Past 2 MB (early February) it gets slow on a phone. Then keep 20 mornings of single options and let build.py write the older levels only.
- The open estimate and the what-if prices are the standard option formula with today's volatility held still. They are estimates and the page says so.
- old_ledger/ holds the files of an earlier page, "Options Desk Ledger", from 12/4 to 12/11. Out of date and not kept up.
