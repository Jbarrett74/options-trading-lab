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
