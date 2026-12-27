# Which stock to pick for a three-week option (2026-12-27)

Decision this was for: which stocks the daily idea looks at first, and whether to look at the call or the put.

**Answer: none of the 12 chart rules helps.** All fail on the design data, so the newer data was not opened. The daily idea keeps comparing the stock's usual moves with the option price (dropped later the same day, see closest_kinds.md). [Certain that they fail this bar, Likely that they are of no use]

Plan: desk/specs/batch_2026-12-27.md, committed in cbe750a before any result. Code: desk/lab/strategies/stock_pick/stock_pick.py, written by an agent, rerun by Claude with an identical table. Data: https://raw.githubusercontent.com/plotly/datasets/master/all_stocks_5yr.csv, 505 members of the S&P 500 in early 2018, signals from 2014-02-10 to 2018-01-17, 992 days, 487 stocks a day.

"Move" is the stock's 15-session return in the direction of the trade, as a share of its own normal 15-session move. "Better than average" is that minus the same figure for all stocks. To pass, t had to be 3.0 or more and the move 0.10 or more.

| Rule | Side | Move | Better than average | t |
|---|---|---|---|---|
| S1 closest to its one-year high | call | +0.147 | +0.020 | 0.8 |
| S2 best past year | call | +0.116 | -0.011 | -0.4 |
| S3 worst past year | put | -0.055 | +0.072 | 1.5 |
| S4 fell most in 5 sessions | call | +0.079 | -0.048 | -1.9 |
| S5 rose most in 5 sessions | put | -0.084 | +0.043 | 2.9 |
| S6 gap up 4% that held | call | +0.112 | -0.030 | -0.7 |
| S7 gap down 4% that held | put | -0.089 | +0.097 | 2.3 |
| S8 new high out of a quiet range | call | +0.124 | +0.030 | 1.2 |
| S9 short dip in an uptrend | call | +0.121 | -0.007 | -0.3 |
| S10 biggest one-day gain in a month | put | -0.072 | +0.055 | 2.3 |
| S11 big volume, small move | call | +0.117 | -0.020 | -0.7 |
| S12 holds up on bad days | call | +0.105 | -0.007 | -0.1 |

- The average stock moved +0.127 for a call and -0.127 for a put, because the market rose. So a call rule needs more than a positive move, it has to beat the average stock, and none did by enough.
- Every put rule still loses. Buying puts on the weakest stocks only lost less than buying puts on any stock.
- **A hint, not proven:** stocks that had just jumped (S5, S10) did a little worse than average over the next three weeks. If anything, that argues against buying a call right after a jump. It comes from 2014 to 2018 and would need its own plan and new data.

## Checks
- A cheating rule that knows the future reached t 35 (needed above 10). 93% of 200 random picks stayed under t 2 (needed 90%). Cutting the data off at 20 random days changed none of 4,442 picks.
- Claude recomputed S1, S2, S3, S4, S5 and S10 with separate short code that leaves the file's bad rows in. Same signs and close to the same sizes. S5 came out at t 3.4 there, but its move is -0.076, so it fails either way.
- The list holds stocks that were in the index in 2018, so past winners are over-represented. That makes calls look better than they were.
- No options were priced here, so there are no win rates or dollar figures.
