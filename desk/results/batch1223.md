# Research batch 2026-12-23 (Q1-Q10), design period 2005 to 2017

Decision this was for: does any of ten signals make the user's own kind of trade worth taking (one SPY call or put near $55, resting sale at +50%, one trade at a time)?

Answer: no. All ten failed at the design stage. Validation (2018 to 2022) and holdout (2023 on) were not looked at.

Spec: desk/specs/batch_2026-12-23.md, committed in 46409bf before the run. Code: desk/lab/strategies/batch1223/. Dollars are per trade on a $55 option, modeled prices.

| Idea | Trades | Won | Average | t | At x1.5 costs | Same option, any day that year | Opposite option, same days |
|---|---|---|---|---|---|---|---|
| Q1 dark-pool buying, call | 63 | 63% | -$1.90 | -0.39 | -$4.61 | -$0.11 | -$10.54 |
| Q2 index gamma below zero, call | 38 | 50% | -$5.74 | -0.96 | -$6.23 | +$2.34 | -$3.71 |
| Q3 month-end rebalancing, SPY against TLT | 54 | 54% | -$1.98 | -0.41 | -$2.72 | -$7.71 | +$4.26 |
| Q4 realized volatility falling fast, call | 81 | 67% | +$2.33 | 0.52 | +$1.03 | -$0.59 | -$20.76 |
| Q5 squeeze break, follow it | 84 | 48% | -$14.65 | -3.24 | -$15.83 | -$4.41 | -$7.85 |
| Q6 even weeks of the Fed cycle, call | 322 | 65% | +$3.87 | 2.03 | +$2.73 | +$2.49 | -$11.74 |
| Q7 strong last half hour, follow it | 263 | 65% | +$2.15 | 0.96 | +$1.45 | -$2.70 | -$0.23 |
| Q8 pullback on low volume, call | 62 | 69% | +$3.30 | 0.67 | +$3.08 | -$1.00 | -$14.59 |
| Q9 follow or fade by autocorrelation | 380 | 57% | -$2.38 | -1.21 | -$2.90 | -$3.18 | +$0.07 |
| Q10 company buyback window | 103 | 57% | -$6.63 | -1.62 | -$6.82 | -$5.70 | -$7.50 |

Pass bar: average above zero at both cost levels, t of 3.0 or more, and better than both comparison columns by t of 2 or more.

What it shows
- The best was Q6 at +$3.87, t 2.03. Calls bought on every session of the same years made +$2.49, so the Fed timing added $1.38 (t 0.72), which is noise. [Likely]
- The four with a positive average (Q4, Q6, Q7, Q8) all missed the t bar. None of the four beat both comparisons.
- A win rate of 60% or more is normal for a +50% sale and is not a sign of an edge. Q1 won 63% of the time and still lost money.
- Q5 lost clearly (t -3.24). Doing the reverse on those days lost $7.85, so the opposite trade is not an edge either.

Mistakes in this batch
- Two ideas were near repeats, which the daily run is not supposed to test. Q3 is the same mechanism as M9 (12/21), with bonds added. Q9 is on the 12/21 list of ideas judged too close to K1c and H1. The specs of earlier batches were checked by family name only. Both failed again, so no verdict depends on this. Eight ideas were new.
- Q2, Q4 and Q8 thresholds or holds were changed after counting how often they fired, before any result was computed. The spec says so.

Checks that passed before any idea was read
- A cheating signal that knows the next five sessions scored t 34, so the harness can see a real edge.
- Calls bought every session at the open came within $1.26 of the same calls from the exit-rule model bought at the close.

Limits
- Option prices are modeled. The price level was corrected with real closes from 2018 to 2026, and earlier years are [Uncertain].
- Q1 and Q2 start in 2011 and Q3 in 2010, because that is where their data starts. Q2 has only 38 trades.
- 2005 to 2017 was mostly a rising market, which helps calls and hurts puts. The comparison columns are there to take that out.
- About 379 variants have now been tried in this lab. A t near 2 is expected by chance from that many.
- No second agent re-ran the batch, because nothing looked like a pass.
