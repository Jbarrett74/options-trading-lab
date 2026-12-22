# Dealer-gamma momentum (gamma_late): results

Spec: desk/specs/gamma_late_2026-12-22.md (commit 0df6297). Price fit and code frozen in 6d3c277, both before the first run. Code: desk/lab/strategies/gamma_late/.

## Step 1, design 2011-05-03 to 2017-12-29 (run once, 2026-12-22 3:36pm ET)
P&L in dollars per one-contract trade after costs. t is the lower of the plain and the month-grouped one. "Move" is SPY's move in the trade's direction, in hundredths of a percent (bp).

| Variant | n | Move | t | P&L | t | P&L at costs x1.5 | Mirror trade | Beats mirror, t | Beats control P, t |
|---|---|---|---|---|---|---|---|---|---|
| L-N, late, gamma below zero | 62 | +9.4 | 0.98 | +8.81 | 1.83 | +7.36 | -3.29 | 1.46 | 1.69 |
| L-Q, late, gamma in its lowest 20% | 166 | +8.3 | 2.06 | +6.00 | 2.24 | +4.92 | -5.66 | 2.89 | 1.90 |
| L-P, late, control | 506 | +3.2 | 2.83 | +0.50 | 0.46 | -0.63 | -3.79 | | |
| L-A, late, every day | 681 | +4.2 | 3.04 | +1.73 | 1.50 | +0.61 | -4.10 | | |
| D-N, day, gamma below zero | 61 | +3.6 | 0.29 | +12.36 | 0.55 | +10.44 | -19.80 | 1.20 | 0.77 |
| D-Q, day, gamma in its lowest 20% | 133 | +6.7 | 0.95 | +16.77 | 1.29 | +15.08 | +1.29 | 0.76 | 1.56 |
| D-P, day, control | 355 | +1.1 | 0.36 | -5.47 | -0.96 | -6.95 | +0.99 | | |
| D-A, day, every day | 496 | +2.6 | 0.93 | -0.06 | -0.01 | -1.60 | +0.26 | | |

- A second agent wrote its own code from the spec and got the same 2,460 triggers, directions and moves.
- All four candidates pass the design step (it asks only for signs, because n is small). By the spec at most two go on, best t first: **L-Q and L-N**. D-N and D-Q stop here.
- Weak spots seen in design: L-Q lost a little in 2016 and 2017, and without its five best trades it makes +$2.32. On L-N the plain move has a t under 1, and part of its P&L comes from big moves in either direction, not from the direction being right.

Finalists written here before the validation run: L-Q, L-N.

## Step 2, validation 2018 to 2022
First run 3:38pm ET had a bug: on four days (2020-03-12, 03-16, 03-18, 03-23) no strike within the code's 120-strike search cost $0.59 or less, and the code bought the at-the-money option at $14 to $21 instead of following the spec. It showed L-N +4.53 (t 0.37) and L-Q +4.26 (t 0.48). The search was widened to 500 strikes and the $60 cap is now enforced by an assert. The design output did not change by a digit. The valid run:

| Variant | Period | n | Move (bp) | P&L | t | P&L at x1.5 | Mirror | Beats mirror, t | Beats control P, t |
|---|---|---|---|---|---|---|---|---|---|
| L-Q | validation | 219 | +4.2 | +5.06 | 1.25 | +3.70 | +0.01 | 0.86 | 1.62 |
| L-Q | design + validation | 385 | +6.0 | +5.47 | 2.14 | +4.23 | -2.44 | 2.10 | 2.24 |
| L-N | validation | 154 | +9.2 | +5.67 | 1.67 | +4.19 | -2.05 | 1.51 | 2.07 |
| L-N | design + validation | 216 | +9.2 | +6.57 | 2.41 | +5.10 | -2.41 | 2.07 | 2.50 |
| L-P control | design + validation | 938 | +2.1 | -0.53 | -0.67 | -1.69 | -2.83 | 1.60 | |

Both finalists pass step 2 as written. Every t sits just above the 2.0 bar, and 2021 and 2022 were about zero or negative for both.


## Side runs on 2011 to 2022, for information only (written before the holdout was looked at)
None of these can change which variants go on. Design and validation together, dollars per trade after costs.

| Run | L-N n | L-N mean | t | L-N worst drawdown | L-Q n | L-Q mean | t | L-Q worst drawdown |
|---|---|---|---|---|---|---|---|---|
| As specified | 216 | +6.57 | 2.41 | 194 | 385 | +5.47 | 2.14 | 471 |
| Threshold 0.30% | 243 | +6.42 | 2.63 | 189 | 440 | +4.77 | 2.26 | 371 |
| Threshold 0.75% | 179 | +7.96 | 2.43 | 240 | 308 | +6.77 | 2.28 | 415 |
| Threshold 1.00% | 158 | +7.49 | 2.08 | 262 | 255 | +7.12 | 2.03 | 583 |
| Entry 5 minutes later | 216 | +5.15 | 1.96 | 248 | 385 | +4.09 | 1.92 | 586 |
| Exit 5 minutes earlier | 216 | +2.75 | 1.45 | 252 | 385 | +2.71 | 1.54 | 331 |
| Both (not in the spec, extra) | 216 | +1.28 | 0.75 | 310 | 385 | +1.41 | 1.05 | 438 |

What they say:
- The size of the move needed does not matter much. The clock does. More than half of the profit comes from the last five minutes, so the rule needs a sale right at 4pm.
- L-Q already breaks gate 4: its worst drawdown is $471 and the limit is $400. Only L-N can still pass everything.
- By year, L-N: 2011 +9.4 (22 trades), 2012 +20.1 (6), 2013 +24.9 (1), 2014 -5.4 (3), 2015 +12.6 (14), 2016 +2.1 (16), 2018 +7.3 (26), 2019 +7.6 (14), 2020 +18.1 (28), 2021 -0.5 (13), 2022 +1.0 (73).
- By year, L-Q: 2011 +22.6 (14), 2012 +20.5 (13), 2013 -0.6 (15), 2014 +7.6 (28), 2015 +4.7 (63), 2016 -0.6 (24), 2017 -8.3 (9), 2018 +15.4 (62), 2019 +3.4 (19), 2020 +8.5 (39), 2021 -5.5 (32), 2022 -1.0 (67).
- The five best trades make 65% of the profit of L-N and 60% of L-Q. Without the best ten the means are +$0.14 and +$0.51.
- Moving the gamma calendar against the trade calendar by any number of trades from 20 up (1,309 shifts) gives a mean as good as the real one in 0.5% of shifts for L-N and 0.1% for L-Q. So low gamma does pick better days than chance. Not checked: whether a high VIX alone would pick the same days.
- With these runs the family has 20 logged variants (8 plus 12, the "both" run counted), right at the limit where the t bar would move from 2.0 to 3.0. No more variants of this family will be run at the 2.0 bar.

## Gate 5, first part: four trigger days after the test window, at real prices
Real Robinhood 5-minute option bars, pulled 2026-12-22 (real_check.py, real_bars_5min.csv). Bought at the 3:30pm mark plus $0.01, sold at the last mark before 4pm minus $0.01, fees included. The four days are after 2026-12-11, so they are not part of the holdout.

| Day | State | Move at 3:30pm | Contract | Bought | Sold | Real P&L | Model P&L |
|---|---|---|---|---|---|---|---|
| 12/14 | Q | -0.64% | 688 put exp 12/15 | 0.59 | 1.26 | +$66.92 | +$26.92 |
| 12/15 | N, Q | -0.74% | 678 put exp 12/16 | 0.56 | 0.84 | +$27.92 | +$26.92 |
| 12/16 | N, Q | +1.39% | 708 call exp 12/17 | 0.49 | 0.44 | -$5.08 | -$23.08 |
| 12/17 | N, Q | +3.22% | 725 call exp 12/18 | 0.56 | 0.50 | -$6.08 | +$1.92 |

- Total +$84 real against +$33 modeled. Some last marks are a few minutes old. With those smoothed the real total is +$77.
- At 3:30pm the model was within 2 to 8 cents of the real marks on average, on options priced $0.25 to $1.00.
- Four trades prove nothing about an edge. What they show is that the model did not flatter the rule on these days.
