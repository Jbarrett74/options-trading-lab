# Rulebook v2 (2026-12-13, tidied 2026-12-22)

Money limits live in paper_trading/real_rules.md, with who set each one. The test bar lives in desk/PREREG.md. This file says how a trading day runs.

## 1. What can trade
- Small real trades (picked by the user from Claude's options, 2026-12-18): two at a time (user, 2026-12-23), max loss $60 each, single long calls or puts for now (user, 2026-12-22), on any big, heavily traded stock or fund (user, 2026-12-23). They have no proven edge, and every proposal says so.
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
4. One idea every market day (user, 2026-12-23): a single call or put on any big, heavily traded stock or fund. It no longer waits for the SPY checks to agree. Trend plus overseas did no better than random days when tested on 12/22, and gamma cannot be tested on past data. How the idea is picked is Claude's choice, and the user can change it:
   - Read the private desk notes and the open trades first. While the IWM put spread and the CoreWeave call are open, any index fund idea fights one of them, so pick stocks or sector funds.
   - Follow the five steps at the top of tools/idea_candidates.py: a live scan (desk/idea_scan.json), daily prices, one strike at a time, quotes, odds. Aim for 6 to 12 contracts with an ask of 0.59 or less, two to five weeks left, no earnings on or before the last sell date (three sessions before expiry) and no SKIP repeated from the last five ideas. The scan brings companies first, the most traded options at the top. It no longer asks for a stock that moved more than its options imply, because that made no difference in 15 years of data (desk/results/closest_kinds.md, test 5).
   - Log the top one: tools/idea_odds.py --saved --log desk/ideas.csv. Say TAKE or SKIP as the tool says, and quote its "tell the user" line. With a TAKE also say what its "not an edge" line says.
   - Before a TAKE goes out, read the news to see why the option is cheap. A buyout or a one-off jump makes it a SKIP. So does a fight with an open trade or a loss pause. Log those with --said SKIP.
   - Only a TAKE with a free slot goes through the risk gate, with the next report date as "earnings" in the proposal file. Only a PASS ends in an order question. After a FAIL, say what failed and ask nothing. With no free slot or a pause on, send the idea anyway and say it cannot be placed.
   - Judge every direction call that is due with tools/score_calls.py (desk/calls.csv).
   - Fill in the result of older ideas once they hit the sale price or reach the sell date. A sale counts only if the option's high minus half the bid/ask gap logged with the idea reached the sale price.
   - One-day trade line, every market day (user, 2026-12-25). Take big names whose options have a bid/ask gap of 5% or less (NVDA, TSLA, AAPL, AMZN, AMD, PLTR, META and the like) that moved most this morning. Quote two or three options at 0.59 or less with at least a week left, judge them with tools/idea_odds.py --cands with sell_by set to today (it then counts only what is left of the day), and report the best one in one line: price, sale price, chance, average, "no proven edge". No direction rule has passed (desk/results/one_day_jump.md). It needs a TAKE, a free slot and the gate like any other trade.
   - When the user asks for a trade, use the playbook, section 3.
5. Research, once steps 1 to 4 are done, under desk/PREREG.md, every variant logged in desk/registry.csv. Each market day starts with one test from the queue at the top of desk/notes/idea_backlog.md, then new ideas from the same file.
   - The queue holds the kinds that came closest to an edge (user, 2026-12-27: "What have been the ways you've been most commonly finding actual edges on this trade? And I want you to just start testing those more frequently."). None has been found, so never call them edges.
   - Each test needs stocks, years or days that kind has not been tried on. The same rule on the same days again is not a test, it only makes a lucky result more likely.
6. Refresh the dashboard (dashboard/README.md, "Refresh"), save, commit, push, update the desk status, report in under 20 lines.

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
- 2026-12-23 (user): any big, heavily traded stock or fund, two small trades at once, one idea every market day.
- 2026-12-23 (Claude): how the daily idea is picked (section 3, step 4), the news check before a TAKE, and reports of up to 20 lines, as in the task's stored prompt.
- 2026-12-26 (Claude): the odds tool now takes a coming dividend out of the stock price, so get_equity_fundamentals is pulled with the other quotes. Before this it made calls on dividend stocks look too good.
- 2026-12-25 (user): short-term updates every day, "I want you giving me updates every single fucking day for short-term jumps". Claude's reading: one line on the best one-day trade in the daily report (section 3, step 4). The scheduled task's stored prompt is unchanged.
- 2026-12-27 (user): test the kinds that came closest to an edge more often. Claude's reading: one every market day, before other research, on new data only (section 3, step 5). The scheduled task's stored prompt is unchanged.
- 2026-12-27 (Claude): the daily idea no longer asks for a stock that moved more than its options imply (section 3, step 4).
- 2026-12-27 (Claude): direction calls are written down and judged (section 3, step 4), and research starts once the trade part is done, because the report is the last thing a run sends (step 5).
- 2026-12-28 (Claude): each run refreshes the dashboard the user asked for on 12/27 (step 6). The scheduled task's stored prompt is unchanged.
