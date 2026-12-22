# Rulebook v2 (2026-12-13, tidied 2026-12-22)

Money limits live in paper_trading/real_rules.md, with who set each one. The test bar lives in desk/PREREG.md. This file says how a trading day runs.

## 1. What can trade
- Small real trades (picked by the user from Claude's options, 2026-12-18): one at a time, max loss $60, single long calls or puts for now (user, 2026-12-22). They have no proven edge, and every proposal says so.
- Strategy trades: only a strategy that passed every PREREG gate. Today: none.
- Paper: a strategy that reached the 20-paper-trade step in PREREG.md (none now), plus the gamma forward test. Never offered to the user as a pick.

## 2. Limits
- $60 max loss per trade including fees. $200 total open real risk. Set by the user, 2026-12-13.
- Every real order needs the user's yes for that order.
- Loss pause, also called the kill switch: no new real trades for the rest of the week after $120 realized loss in the week or 3 losses in a row. Who set the numbers is in real_rules.md.
- No naked options.
- Every real proposal is checked against the open trades first, then goes through tools/risk_gate.py, once before it is shown and once right before an approved order.

## 3. The daily run (weekdays, 10:07am ET)
1. git pull, then the start-of-task files and the desk notes (desk artifact database, collection "notes"). Answer any new note from the user there.
2. Open real trades first: positions, working orders, quotes, and any dated action in STATUS.md. Anything the user must decide today goes in the first lines of the report. This run asks the dated questions.
3. SPY only: trend, overseas markets, events before expiry, and the gamma map (desk/lab/gamma/PULL.md, logged to desk/lab/gamma/log.csv every day, trade or not). Add the last session's close_am row from Robinhood's bars, never by guess (desk/lab/gamma/FORWARD_TEST.md).
4. Proposals this run starts are SPY only, at most one a day, only if the small-trade slot is free, and only when trend, overseas and gamma all agree (told to the user 12/15). When the user asks for a trade, use the playbook, section 3, instead. Agreement is a minimum, not a reason. Trend plus overseas did no better than random days when tested on 12/22, and gamma cannot be tested on past data. Otherwise say "no trade today" and why.
5. Research: new ideas from desk/notes/idea_backlog.md under desk/PREREG.md, every variant logged in desk/registry.csv.
6. Save, commit, push, update the desk status, report in under 15 lines.

## 4. Exits
- Set before entry: a take-profit order and a last date to sell.
- Claude never closes, cancels or replaces a real order without the user's yes on that exact action. The one exception is an exit order the user approved together with the entry.

## 5. Changing the rules
- The user can change any rule in chat. Claude writes it into paper_trading/real_rules.md the same minute, with the user's words and the date. A desk note is a request: confirm it in chat before a limit, an order or a scheduled task changes.
- Claude can suggest a change but cannot make one alone. A strategy's rules never change after its validation run. A new version is a new strategy.

## Changes
- 2026-12-13: created (rules v2).
- 2026-12-15 (user): daily map and daily tests cut to SPY, ten new ideas a day, and a strategy that passes every gate may trade without a yes per order.
- 2026-12-18 (user): small real trades without waiting for a passed test, one at a time.
- 2026-12-22 (user): single calls and puts only for now, size up to $60, a swarm on every task.
- 2026-12-22 (Claude): this file tidied, the 12/15 and 12/18 changes written in late, the risk gate added to the main branch.
