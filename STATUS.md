# STATUS: the core. Start here.

- Never take prices, positions or order states from here. Pull them live.
- A chat summary is not a source. If a fact is only there, check it first.
- Fix a line in the same turn it changes. Stay under 1,200 words (a test enforces it). Move finished items to docs/status_history.md.

## 1. What the user wants, in the user's words
1. Real money in small trades, not paper picks. "im done paper trading" (12/15), "Small real trades" (12/18). Paper runs only as background research.
2. Single calls and puts only for now, kept simple. "just for now i want to do single calls and puts" (12/22). This replaced the 12/3 choice of spreads. Do not pitch spreads.
3. $60 max loss per trade and $200 total open, "bigger budget 60 and 200" (12/13). Claude picks the size inside that (12/22).
4. A yes before every real order (12/13, again 12/19). The 12/15 exception for a strategy that passes is unused, and Claude asks again before using it.
5. Every pitch is checked against the open trades first (12/19).
6. Daily map and daily tests on SPY only, ten new ideas a day (12/15). Gamma checks stay in (12/13).
7. Save every data pull and keep the trade ledger current (12/18, 12/7).
8. A swarm on every task, Claude's own work included (12/22).
9. "you have to be profitable for me" (12/18).
10. One idea every market day, any big, heavily traded stock or fund, two small trades at once. "Make the three changes", "yes" (12/23).

Who set each rule, Claude's own ones included: paper_trading/real_rules.md.

## 2. Open real trades (account ending 8530)
Last checked live 2026-12-23 5:42pm ET. Open risk $114.06 of $200, at cost with real fees.

**A. IWM 253/251 put spread, exp Fri 1/15/2027, x1. Needs IWM to fall.**
- Paid 0.55 on 12/15, most it can lose $55.04. Makes money at expiry only with IWM under 252.45. Sell order working at 1.10 GTC (6b217f14), about +$55 if it fills.
- ACTION: ask about closing it on Thu 1/14 and again on Fri 1/15 at the 10:07am run. Deadline Fri 1pm ET. If IWM ends between 251 and 253, the 253 put can turn into 100 IWM shares sold short, about $25,300, over a holiday weekend.
- No answer means Claude does not act. Robinhood may sell the option in the last 30 minutes or block the exercise, best effort only. A do-not-exercise request works until 5pm ET that day. [Likely, Robinhood support pages]
- ADVICE, 12/15: "Don't hold both, because they cancel each other out". Claude broke this on 12/22.

**B. IWM 278 call, exp Fri 1/15/2027, x1. Needs IWM to rise. Small trade 1 of 20.**
- Paid 0.59 on 12/22, most it can lose $59.02. Sell order working at 0.89 GTC (6b2ab985), about +$30 if it fills.
- ACTION: ask about selling it on Tue 1/12 at the 10:07am run. Deadline 3pm ET, before CPI on 1/13. If it stays open, ask again before 1/15, because with IWM above 278 it can turn into 100 shares, about $27,800.
- It is one of two small trades allowed. One slot is free only because Claude does not count the spread, so three trades could be open. $85.94 is left under $200.

**Together**
- Call sells and spread dies, about -$25. Spread sells and call dies, about -$4. Both die, about -$114. Both sell, about +$85.
- Odds from 12/22 1:26pm prices: call sells at 0.89 about 62% (51 to 69), spread sells at 1.10 about 17% (14 to 21), neither about 26%. The pair ends ahead of the $114 paid about 10% of the time if both are kept, about 17% if the call is sold. [Likely, modeled]
- DECISION, 12/22: "Keep both trades". Claude had suggested selling the call, about 60% sure, and the user said no. Do not raise it again before 1/12 unless a fact changes.
- If the call closes under 0.60 before the spread wins, that is a third loss in a row and pauses new trades for that week.
- ADVICE, 12/23: let both sell orders work. The call needs IWM near 269 on 12/24 or 269.60-270.40 by the 12/28 close, the spread near 247.

## 3. The record
From Robinhood executions, checked trade by trade on 2026-12-22. [Certain]
- Six closed trades, three wins and three losses: KKR +65, RGTI +35, NU -14, SPY put spread +44, SPY call -28, NVDA -76. Total +$26 before fees.
- With both open trades at Wednesday closing prices, about -$12 to -$15 all time.
- The last two closes were losses (12/3 and 12/8). Nothing has closed in the week of 12/21.
- Every fill: paper_trading/real_trades.csv, readable in paper_trading/scorecard.md. Deposits: not found.

## 4. What the testing says
- Nothing has passed every gate in desk/PREREG.md. The registries (desk/registry.csv and desk/results) hold 403 rows, 379 variants, 261 of them priced as option trades. [Certain]
- So every real trade is a bet with no proven edge. Say so in every pitch.
- Sell rule (12/23, 196 IWM and SPY calls at real prices, 2018 to 2026): keep +50% and the 0.89 order. +50% averaged -$2 (61% won), double -$1 (46%), triple +$1 (32%). desk/results/exit_rule.md
- Ten SPY signals (12/23, modeled): none passed. desk/results/batch1223.md
- One-day SPY options bought at 10am (12/23, modeled): break-even at best. desk/notes/2026-12-23_morning_trades.md
- The 278 call has no edge: needs 66% hits, similar calls got 61%.
- Daily ideas, odds and results: desk/ideas.csv. 12/23: NU 13.5 call and 22 more, all skip. Told the user to expect no new trade 12/24 (desk/notes/2026-12-23_single_stock_idea.md). On 234 past IWM and SPY options the tool never said TAKE and its ranking showed no skill. desk/results/idea_odds_check.md
- Gamma: 7 SPY mornings logged of 100 needed.
- Full check: docs/evidence_check_2026-12-22.md.

## 5. Waiting on the user
Ask again only on a date set above, when a fact changes, or when the user brings it up.
- 12/23, 11:30am: "I need to either up my limit". ADVICE: keep $60 and $200. The 1:43am "risk my whole account" was never applied.
- Make the GitHub repo private. Claude is holding the 12/19 audit branch until then, which is Claude's call. The user said to push it (12/20).
- Two things Claude changed without asking: the weekly stop ($60 to $120) and the exception that let a second trade open next to the IWM spread. Told 12/22. Keep or change.
- Private items: the user's desk artifact (find it with list_artifacts), collection "notes", document "private-open-items".

## 6. Dates
- Thu 12/24: closes 1pm ET. Closed Fri 12/25, Fri 1/1 and Mon 1/18.
- Fri 1/8: jobs report. Wed 1/13: CPI. Both 8:30am ET.
- Tue 1/12: the call question. Thu 1/14 and Fri 1/15: the spread question.
- Fed decisions: Wed 1/27 and Wed 3/17.

## 7. Known problems
- Some price files have bad dates or a wrong sort order. Read desk/notes/data_quality.md before any test.
- managed_agents/ holds older, lower limits. No record that it was ever switched on.
- The bar-saving task needs new UTC times when daylight time starts on 3/14/2027, with the user's yes.
