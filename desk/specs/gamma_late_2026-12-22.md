# Dealer-gamma momentum (family gamma_late), pre-registered 2026-12-22 before any run

Written and committed before any price after a trigger, any signed move or any P&L of these rules was computed. Seen so far: how many days fire (table below) and today's live quotes. Code: desk/lab/strategies/gamma_late/.

The decision this test makes: does the desk have one rule worth a small real trade when it fires, or not.

## Idea
Options dealers hedge. When they are net short gamma they must buy after the market rises and sell after it falls, so a move that has already started gets pushed further, mostly near the close. When they are net long gamma they do the opposite. Published for index futures by Baltussen, Da, Lammers and Martens (Journal of Financial Economics, 2021): the return from yesterday's close to the last half hour predicts the last half hour. Nothing in desk/registry.csv or desk/results tests gamma, because PREREG said no gamma history existed.

## New data
- Daily index gamma estimate (GEX, dollars) from SqueezeMetrics, 2011-05-02 to 2026-12-21, 3,934 rows, from the public mirror github.com/caribbel/DIX. No license was found, so the file stays local (fetch_gamma.sh). Checked: every row matches an SPY session, no gaps, no duplicates, SPX/SPY ratio steady.
- The row for a session is public that evening or early the next morning. A rule on session t uses row t-1 only.
- Limits: it is one firm's estimate with a fixed assumption about which side dealers are on. Whether old rows were ever revised is not known.
- Not the same thing as the desk's own SPY map, whose forward test goes on unchanged.

## Rules
Session t is used only if it is a full day (not the day after Thanksgiving, 12/24 or 7/3 half days) and not the third Friday of March, June, September or December (SPY goes ex-dividend, so yesterday's close is not comparable).
- r = last SPY price before the decision time / yesterday's close - 1. A trade needs |r| >= 0.50%.
- Direction: with the move. Call if r > 0, put if r < 0. One contract.
- Two windows:
  - L (late): decide at 15:30 ET. Buy the option that expires the next session, sell at the last regular price of the day. Robinhood does not open same-day expiries after 15:30 [Likely], so next-day it is.
  - D (day): decide at 10:30 ET. Buy the option that expires today, sell at 15:25, before Robinhood's cutoff.
- Two gamma conditions on row t-1:
  - N: GEX below zero.
  - Q: GEX in the lowest 20% of its last 252 rows, that row included (at least 60 rows).
- Four candidates: L-N (the main one), L-Q, D-N, D-Q.
- Controls, never candidates: L-P and D-P (neither N nor Q), L-A and D-A (every day with |r| >= 0.50%).

Entry price of SPY: first trade at or after the decision time. No price at or after the decision time is used in the signal.

## Option prices
- The market path is scaled so that yesterday's close equals 705.29 (SPY, 2026-12-11), $1 strikes, and today's option menu (an expiry every day) is assumed for all years. Daily expiries exist only since November 2022, so older years answer "would this work with today's options", not "could it have been traded then".
- Contract: the strike closest to the money, starting at the first one out of the money, whose modeled ask is at most $0.59 (so cost plus fees is at most $60).
- Volatility level and shape for options with 0 or 1 session left are fitted on real SPY prices only (closes one session before expiry 2018 to 2026 in desk/lab/realopt/iv_points.csv, and saved real quotes from December 2026), with VIX known at the time as the input. The fit is written to params_short.json and committed before the first P&L run. It never sees a trigger or a P&L.
- Buy at mid plus the half width, sell at mid minus the half width, rounded against us to the cent. Half width = the larger of the engine's and $0.01, and at least $0.02 when VIX is 30 or more. Real quotes today are $0.01 wide in total, so this charges about twice the real cost. Fees $0.04 each way. Robustness: half width and fees x1.5.

## Gates, in order. Any failure stops the candidate.
1. Design, 2011-05-03 to 2017-12-29: n >= 30, mean P&L above zero at costs x1.0 and x1.5, mean signed SPY move above the control P in the same window, mean P&L above the mirror trade (same day, opposite option).
2. At most two candidates go on, the best design t first. Validation, 2018 to 2022, one look each: mean above zero at x1.0 and x1.5, n >= 100 and t >= 2.0 on design plus validation, and on the same data it beats the mirror trade and the control P by t >= 2.0 each. The t used is the lower of the plain one and the one with errors grouped by calendar month.
3. Holdout, 2023-01-03 to 2026-12-11, one look: mean above zero at x1.0 and x1.5.
4. From $1,000 at one contract, worst drawdown under $400 over all periods.
5. Real option prices: the model against real 5-minute or 30-minute option bars from the last sessions, and a reprice of every trigger day that has real bars. PREREG gate 9 cannot be done in full, because Robinhood keeps only about 7 to 9 sessions of intraday option bars.
6. Then 20 paper trades at real quotes (PREREG 7), unless the user decides otherwise.
The t bar is 2.0 because the family has 8 variants. If more than 20 end up logged, it becomes 3.0.

Information only, for a candidate that reaches step 2, never used to pick: thresholds 0.30%, 0.75% and 1.00%, entry five minutes later, exit five minutes earlier, results by year.

## Trigger days (dates only, seen before writing this): design / validation / holdout
| | L | D |
|---|---|---|
| N | 62 / 154 / 32 | 61 / 136 / 27 |
| Q | 166 / 219 / 97 | 133 / 184 / 89 |
| P (control) | 506 / 432 / 380 | 355 / 325 / 257 |
| A (control) | 681 / 668 / 482 | 496 / 524 / 349 |

The 0.50% threshold was picked with these counts in view, not with any outcome.

## Considered and not run
- Noise-area intraday trend on SPY (Zarattini, Aziz and Barbon, 2024). Three public replications agree that it made nothing after publication: Sharpe about 0 since 2025, 0.39 for May 2024 to March 2026, and 0.03 after April 2024. A test here could not change the decision.
- Five-minute opening range breakout. Same authors, same kind of rule, no post-publication record found.
- Buying options after low gamma for a multi-day hold. Needs a direction, and the lab's dip-buying tests already failed.
