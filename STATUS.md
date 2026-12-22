# STATUS: the core. Start here.

Rebuilt 2026-12-22 from raw sources (Robinhood's order list, the raw chat log, the code). The old page is in docs/status_history.md, for lookups only. It mixed three sets of money limits.

- Never take prices, positions or order states from here. Pull them live.
- A chat summary is not a source. If a fact is not here, in Robinhood or in the repo, it is unknown until checked.
- Fix a line in the same turn it changes. Keep this page under 1,200 words. Move finished items to the top of docs/status_history.md.

## 1. What the user wants, in the user's words
1. Real money in small trades, not paper picks. "im done paper trading" (12/15), "Small real trades" (12/18).
2. Single calls and puts only for now, kept simple. "just for now i want to do single calls and puts" (12/22). Also chosen on 11/27 and 12/2. Do not pitch spreads.
3. $60 max loss per trade and $200 total open, "bigger budget 60 and 200" (12/13). Claude picks the size inside that (12/22).
4. A yes before every real order (12/13, again 12/19). That lifts only for a strategy that passes every test (12/15). None has.
5. Every pitch is checked against the open trades first (12/19).
6. Daily map and daily tests on SPY only, ten new ideas a day (12/15). Gamma checks stay in (12/13).
7. Save every data pull and keep the trade ledger current (12/18, 12/7).
8. A swarm on every task, Claude's own work included (12/22).
9. "you have to be profitable for me" (12/18).

One trade at a time, the +50% sell target, the loss pause, the weekly stop and the test gates came from Claude. Who set what: paper_trading/real_rules.md.

## 2. Open real trades (account ending 8530)
Last checked live 2026-12-22 1:48pm ET. Open risk $114.06 of $200.

**A. IWM 253/251 put spread, exp Fri 1/15/2027, x1. Needs IWM to fall.**
- Paid 0.55 on 12/15, most it can lose $55.04. Makes money at expiry only with IWM under 252.45. Sell order working at 1.10 GTC (6b217f14), about +$55 if it fills.
- ACTION Fri 1/15: if it is still open, ask the user that morning about closing it by 1pm ET. If IWM ends between 251 and 253, the long 253 put is exercised and leaves 100 IWM shares sold short, about $25,300, over a holiday weekend.
- The user said no to closing it on 12/17. An exit if IWM goes above 268 was offered that day and never decided.
- ADVICE, 12/15: do not hold a bullish IWM trade next to it. Claude broke this on 12/22.

**B. IWM 278 call, exp Fri 1/15/2027, x1. Needs IWM to rise. Small trade 1 of 20.**
- Paid 0.59 on 12/22, most it can lose $59.02. Sell order working at 0.89 GTC (6b2ab985), about +$30 if it fills.
- ACTION Tue 1/12: ask the user about selling it by 3pm ET, before CPI on 1/13. If it stays open, ask again before 1/15.
- It holds the one small-trade slot. No new small trade until it closes.

**Together**
- Call sells and spread dies, about -$25. Spread sells and call dies, about -$4. Both die, about -$114. Both sell, about +$85.
- Odds from 12/22 1:26pm prices: call sells at 0.89 about 62% (51 to 69), spread sells at 1.10 about 17% (14 to 21), neither about 26%. The pair ends ahead of the $114 paid about 10% of the time if both are kept, about 17% if the call is sold. [Likely, modeled]
- IWM levels that would fill them (estimate): call 268.5 on 12/23, 271 on 12/31, 276 on 1/12. Spread 247 on 12/23, 249 on 1/8, 251.4 on 1/15.
- VIEW, 12/22: sell the call, keep the spread. A second analyst working blind agreed, about 60% sure. The average result is about the same either way, but selling the call cuts what can still be lost from about $80 to under $20. At 0.60 or better it is not a loss.
- To close either one: get the user's yes, cancel its working sell order, confirm the cancel, then sell.

## 3. The record
From Robinhood executions, checked trade by trade on 2026-12-22. [Certain]
- Six closed trades, three wins and three losses: KKR +65, RGTI +35, NU -14, SPY put spread +44, SPY call -28, NVDA -76. Total +$26 before fees.
- With the two open trades at 1:48pm ET prices, about -$3 to -$5 all time.
- The last two closes were losses. A third in a row pauses new trades for the rest of that week.
- Every fill is in paper_trading/real_trades.csv, readable in paper_trading/scorecard.md. Deposits: not found.

## 4. What the testing says
- Nothing has passed every gate in desk/PREREG.md. The logs hold 356 rows, about 335 different variants, 218 of them priced as option trades. [Certain]
- So every real trade today is a bet with no proven edge. Say that in every pitch.
- Costs are the main drag. $1-wide SPY spreads near the money come out near zero at the mid price and lose $7 to $11 after the bid/ask (modeled). Trend plus overseas did no better than trading every day.
- The 278 call showed no edge: 60 to 69% modeled wins against a 66% break-even.
- Gamma: 6 SPY mornings logged of 100 needed, none complete. It supports no claim yet.
- Full check: docs/evidence_check_2026-12-22.md.

## 5. Waiting on the user
Asked once. No answer means nothing changes. Raise again only when a fact changes or the user brings it up.
- The IWM 278 call: sell it now or keep it. Asked 12/22.
- Make the GitHub repo private. The 12/19 audit report stays on a local branch until then. Never push an audit branch while the repo is public.
- Private items: desk artifact database, collection "notes", document "private-open-items".

## 6. Dates
- Wed 12/23, 8:30am ET: PCE inflation and Q3 GDP.
- Thu 12/24: closes 1pm ET. Closed Fri 12/25, Fri 1/1 and Mon 1/18.
- Fri 1/8, 8:30am ET: jobs report.
- Tue 1/12, 3pm ET: the 278 call question. Wed 1/13: CPI.
- Fri 1/15, 1pm ET: the spread question. Both trades expire that day.
- Fed decisions: Wed 1/27 and Wed 3/17.

## 7. Known problems
- desk/lab/data/iwm_daily.csv has wrong prices on 2000-06-07 to 06-13, 2005-02-17, 2005-02-24, 2005-03-30, 2005-03-31, and an unadjusted split on 2005-06-09. Repair or skip those dates.
- The SPY 1-minute file is in US/Eastern time, stored newest first until October 2025. Sort it before use.
- The gamma log has no closing row for any of its 6 SPY sessions. Fill them in.
- managed_agents/ still holds older, lower limits. Nothing runs from it.
- Three SPY paper spreads that expired 12/18 were closed without a score, because no final price was saved.
- tools/risk_gate.py does not check whether two trades fight. That check is by hand, first.
- The bar-saving task's UTC times are an hour off once daylight time starts on 3/14/2027.
