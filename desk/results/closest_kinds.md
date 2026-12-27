# The kinds that came closest to an edge, tested on new data (2026-12-27)

The user, 2026-12-27: "What have been the ways you've been most commonly finding actual edges on this trade? And I want you to just start testing those more frequently."

**Answer: no edge has been found in any kind. The kinds that came closest were tested on prices and years they had not seen, 18 versions in five tests, and all 18 fail.** [Certain about the tests, Likely about the future]

Plan: desk/specs/closest_kinds_2026-12-27.md, committed in bd2d6b9 before any result. Tests 4 and 5 were added in d067734 and 450e5f9, each before its own first number. Code and data: drop_call, report_runup, report_season, drop_market and cheap_options in desk/lab/strategies/.

## Which kinds came closest
Read from all registries (550 rows, 526 versions) by Claude and by a second agent working alone. Same order.

| Kind | How far it got | Why it broke |
|---|---|---|
| Calls after a sharp drop (about 100 versions) | 6 versions had t of 2 or more in 2005 to 2017. The best, an IWM call spread, made +19, +17 and +23 a trade in three periods | The model priced IWM options too cheap. 32 real trades made +5, t 0.4 |
| The last half hour when dealers must hedge (7) | 2 passed 2011 to 2022, t 2.4 and 2.1 | Nothing since 2021 |
| A call ahead of a company report (13) | +9.61 per $55 on real prices, t 2.4 | Mostly the whole market rising in those weeks |
| Same-day put spreads in an uptrend (69) | +2.63 (t 1.5), then +4.92 (t 2.3) | Loses over $60 when wrong, and spreads are switched off |

Nothing close: index chart patterns, selling premium, intraday levels, other markets, 15-minute Bitcoin.

## Test 1. A cheap call after IWM or SPY drops, real option prices, 2018 to 2026
250 drop days. Dollars per $55 option after costs. The last two columns leave out sales at the opening bell, see "A fault" below.

| | Drop | Bought | Trades | Average | t | Won | 2018 to 2021 | 2022 to 2026 | IWM | SPY | Average, no opening sales | t |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D1 | 1% | next day's close | 174 | -3.93 | -1.0 | 55% | +6.99 | -11.10 | -10.35 | +4.75 | -8.42 | -2.7 |
| D2 | 1% | same day's close | 204 | +1.88 | 0.5 | 60% | +6.38 | -1.15 | -4.00 | +10.10 | -3.90 | -1.4 |
| D3 | 1.5% | next day's close | 95 | -5.29 | -0.9 | 49% | +6.35 | -13.40 | -14.90 | +7.92 | -12.48 | -2.9 |
| D4 | 1.5% | same day's close | 109 | +1.84 | 0.3 | 55% | +6.08 | -1.03 | -10.40 | +20.63 | -7.84 | -2.1 |

- IWM, the best one in December, lost in all four. The four versions also lost in 2022 to 2026.
- SPY looks good only because of sales at the opening bell that the code prices too well. The largest was +462 on 2018-02-05, a day SPY fell 4%. Without them SPY is below zero in all four.
- None beat calls bought on ordinary days (-1.99, 196 trades) by more than luck. Best t 0.7.

## Test 2. Do stocks rise ahead of their own report? 7,683 reports, 413 stocks, 2013 to 2018
Excess over quiet stocks in the same days, in normal daily moves. Needed 0.25 with t 3.0.

| | Which reports | Held | Reports | Excess | t |
|---|---|---|---|---|---|
| R1 | all, call | 10 sessions | 7,604 | +0.020 | 0.3 |
| R2 | all, call | 5 | 7,622 | -0.004 | -0.1 |
| R3 | last report was a good surprise, call | 10 | 1,795 | +0.024 | 0.3 |
| R4 | last report was a bad surprise, put | 10 | 1,661 | +0.032 | 0.4 |
| R5 | best 10% of the past year, call | 5 | 684 | +0.070 | 0.8 |
| R6 | follow the sector's first reports | 5 | 1,544 | +0.034 | 0.5 |

## Tests 3 and 4. The whole market, 1970 to 2004
- S1, reporting season: -0.003% a session against other sessions, t -0.1, 140 quarters. For information, 2005 to 2026: +0.037%, t 1.4.
- M1, five sessions after a 1% drop: -0.32% against an average stretch, t -2.1, 378 drops. M2, twelve sessions: -0.18%, t -0.8. If anything the market kept falling, and only until 1987 (five sessions -0.68%, t -2.9). For information, five sessions, 2005 to 2017: +0.30%, t 1.8. 2018 to 2026: +0.06%, t 0.2.

## Test 5. Do options that look cheap against the stock's own swings pay better? 18 stocks and funds, 2011 to 2026
A call and a put at the stock's price, half the money in each, held 21 sessions. Extra is the result minus the same trade on every ordinary day for the same names (-8.69 per $55 over all names).

| | Buy when | Buy days | Average | Extra | t of the extra |
|---|---|---|---|---|---|
| C1 | the last 20 and 60 sessions were at least as wild as implied (the filter the daily idea used) | 3,120 | -8.69 | -1.69 | -1.0 |
| C2 | implied against 60 sessions is in its lowest 20% | 4,436 | -9.81 | -1.55 | -1.0 |
| C3 | implied against 252 sessions is in its lowest 20% | 4,397 | -8.55 | -0.52 | -0.2 |
| C4 | the 3 cheapest names that day | 5,271 | -7.03 | -0.52 | -0.3 |
| C5 | implied is in its lowest 10% | 5,441 | -7.84 | +1.49 | 0.9 |

The table is 2011 to 2017. C1 was also read on 2018 to 2022 (-2.12) and 2023 to 2026 (+1.58). Over all years its extra is -1.08, t -0.7. The plan said drop the filter if the extra is below zero in two of three periods. It is.

## What changes
- The daily idea no longer asks for a stock that moved more than its options imply. The same cut also sat in the live scan twice, which the plan had missed, so it came out there too. The scan now brings companies first, the most open option contracts at the top. A dry run on 12/27 gave 36 names, up from 21.
- tools/idea_odds.py keeps the check, because there it can only say SKIP. A TAKE now says in its own output that it is not an edge.
- No pitch may call "buy the drop" a tested rule. No lean to calls in January, no preference for stocks about to report.
- The rest of the research order is in desk/RULEBOOK.md, section 3, step 5, and the queue is at the top of desk/notes/idea_backlog.md.

## A fault in shared code
trade() in desk/lab/strategies/exit_rule/real.py prices a sale at the opening bell with the average of the last and the same day's closing implied volatility. When fear jumps after the open, that invents a good sale. The +50% sell rule was judged with the same code, so it was checked again without those sales. It stands. Selling at double was +9.29 better in 2018 to 2021 and -4.43 worse in 2022 to 2026, at triple +8.86 and -5.39, so both still miss "better in both periods". The average of the +50% rule falls from -2.06 to -3.69 a trade. New tests use gap=False.

The hint from that test, look once a day at the close instead of leaving an order, got no support here. It changed D1 to D4 by +0.74, +0.04, -2.48 and -5.65.

## Checks
- Two agents rebuilt the five tests between them, from the plan, with their own code and without seeing results. Same verdict on all 18. For test 1 the checker was given a harsher sale (at the close only, never more than +50%) and got -18.46, -16.81, -21.46 and -22.99. Claude's code gives the same four numbers with that sale.
- Test 2: volume on the report day was 2.3 times normal and the move 3.5 times normal, so the dates are right. The same windows moved 30 sessions earlier show t 0.5 and 1.4.
- Test 5: a cheating filter that knows the coming swings gains +18.24 over ordinary days (t 5.9), random days -0.33 (t -0.3). The checker also ran made-up prices where every option is fair. There the old filter shows about +1.2, because implied volatility tends to climb back after a fall. So the true value of the filter is, if anything, below the figures above.

## What it cannot say
- Test 1 has a margin of error of $4 to $6 a trade. An edge of $9 or more would have shown. A small one could hide.
- Tests 2 to 4 are stock moves without options. Test 2 covers S&P 500 members of early 2018 only.
- Test 5 uses volatility indexes, not real quotes, and options at the stock's price held to the end. The desk buys cheaper ones further out and sells at +50%.
