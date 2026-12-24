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
Last checked live 2026-12-24 10:18am ET. Open risk $55.04 of $200, at cost with real fees.

**A. IWM 253/251 put spread, exp Fri 1/15/2027, x1. Needs IWM to fall.**
- Paid 0.55 on 12/15, most it can lose $55.04. Makes money at expiry only with IWM under 252.45. Sell order working at 1.10 GTC (6b217f14), about +$55 if it fills.
- ACTION: ask about closing it on Thu 1/14 and again on Fri 1/15 at the 10:07am run. Deadline Fri 1pm ET. If IWM ends between 251 and 253, the 253 put can turn into 100 IWM shares sold short, about $25,300, over a holiday weekend.
- No answer means Claude does not act. Robinhood may sell the option in the last 30 minutes or block the exercise, best effort only. A do-not-exercise request works until 5pm ET that day. [Likely, Robinhood support pages]

**Closed 12/24: the IWM 278 call.** Sold at 0.76 at 10:17am ET, +$16.96 after fees. The user said "Sell IWM call" to selling for 0.70 or more. The 0.89 order was cancelled first. Both small trade slots are free.

## 3. The record
From Robinhood executions, checked trade by trade on 2026-12-22, the IWM call added 12/24. [Certain]
- Seven closed trades, four wins and three losses: KKR +65, RGTI +35, NU -14, SPY put spread +44, SPY call -28, NVDA -76, IWM call +17. Total +$43 before fees.
- With the open spread at 10:14am prices on 12/24, about -$2 to -$3 all time.
- The last close was a win (12/24), so there is no losing streak now.
- Every fill: paper_trading/real_trades.csv, readable in paper_trading/scorecard.md. Deposits: not found.

## 4. What the testing says
- Nothing has passed every gate in desk/PREREG.md. The registries (desk/registry.csv and desk/results) hold 403 rows, 379 variants, 261 of them priced as option trades. [Certain]
- So every real trade is a bet with no proven edge. Say so in every pitch.
- Sell rule (12/23, 196 IWM and SPY calls at real prices, 2018 to 2026): keep +50% and the 0.89 order. +50% averaged -$2 (61% won), double -$1 (46%), triple +$1 (32%). desk/results/exit_rule.md
- Daily ideas, odds and results: desk/ideas.csv. All skip so far. The tool has not shown it can pick winners. On 12/24 two flaws that flattered calls were fixed. desk/results/idea_odds_check.md
- Best bet at any price for 12/24: NU 13 call, exp 2/19, 1.01 at 9:58am. About break-even, pass. It needs 0.94 with NU near 13.30. desk/notes/2026-12-24_biggest_bet.md
- Gamma: 8 SPY mornings logged of 100 needed.
- Full check: docs/evidence_check_2026-12-22.md.

## 5. Waiting on the user
Ask again only on a date set above, when a fact changes, or when the user brings it up.
- 12/24, 10:17am: "i want a full port on some options, either on a short or a long or a sorry, a call or a put, and something really fucking good". Same wish as 12:50am ("whatever is in my whole account im willing to risk on the higest bet you have"). Claude is searching. $60 and $200 stay until a yes to one exact trade.
- Make the GitHub repo private. Claude is holding the 12/19 audit branch until then, which is Claude's call. The user said to push it (12/20).
- Two things Claude changed without asking: the weekly stop ($60 to $120) and the exception that let a second trade open next to the IWM spread. Told 12/22. Keep or change.
- Private items: the user's desk artifact (find it with list_artifacts), collection "notes", document "private-open-items".

## 6. Dates
- Thu 12/24: closes 1pm ET. Closed Fri 12/25, Fri 1/1 and Mon 1/18.
- Fri 1/8: jobs report. Wed 1/13: CPI. Both 8:30am ET.
- Thu 1/14 and Fri 1/15: the spread question.
- Fed decisions: Wed 1/27 and Wed 3/17.

## 7. Known problems
- Some price files have bad dates or a wrong sort order. Read desk/notes/data_quality.md before any test.
- managed_agents/ holds older, lower limits. No record that it was ever switched on.
- The bar-saving task needs new UTC times when daylight time starts on 3/14/2027, with the user's yes.
