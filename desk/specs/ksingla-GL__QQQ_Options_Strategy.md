# ksingla-GL/QQQ_Options_Strategy

## Source
- Repo: https://github.com/ksingla-GL/QQQ_Options_Strategy (commit 4c57b9e, 2026-11-07)
- Read 2026-12-13 by shallow clone (read only, nothing run): README.md, EXPERIMENTS.md, backtest/config.py, backtest/signals.py (definitions only), backtest/market.py (gate inputs only).
- Not read: docs/QQQ_Weekly_Credit_Spread_Spec_v1.pdf, docs/QQQ_Credit_Spread_Backtest_Report_v1.pdf.
- License: no LICENSE file. All rights reserved by default. Rules are described here in our own words; no code copied.

## Claimed result
- Negative. "No version made money after realistic costs over March 2016 to April 2025" on 1-minute real bid/ask chains (ThetaData).
- As specified (2x stop): 1,489 trades, 53% win, -$15,391 on a fixed $45,000 base, profit factor 0.49.
- Best 7-day combination (NDX regime + 5 delta + 5x stop + low-cost execution): -$552, profit factor 1.05, and the author says it was tuned on the data it was scored on.
- Trend-timed entries lost about as much per trade as a no-signal weekly put spread. Costs: the 3x-stop version earned $1,411 before costs and paid $13,821 in costs.
- Only positive row: 45-day expiry, regime, no stop, exits at mid: +$1,617. Negative (-$7,712) when exits pay the bid/ask.
- In/out-of-sample: all tuning used 2016-03 to 2025-04-30. The final year to October 2026 was held back and no version earned a test on it. So every number above is in-sample.

## Rules (spec defaults in config.py)
| Item | Rule |
|---|---|
| Ticker | QQQ options; signals on QQQ, gates on NDX, VIX, VIX3M |
| Structure | Put credit spread when the 15-minute trend is up; call credit spread when it is down |
| Entry time | Any 15-minute bar close from 09:45 to 15:45 ET |
| Signal | Trend state from two time-series-forecast moving averages (linear-regression endpoint) of 14 and 26 bars on 15-minute closes: up when fast > slow and close > fast; down when the mirror holds; else neutral. MACD(12,26,9) histogram sign on 15-minute bars must agree with the trend. |
| Expiry | Expiry nearest 7 calendar days out, allowed 5-9 |
| Short strike | OTM strike nearest 10 delta (real chain delta) |
| Width | About 0.70% of QQQ price (the spec's $5 at QQQ about $715) |
| Minimum credit | 0.04% of QQQ price (the spec's $0.30 at QQQ about $750) |
| Gates | No new entry when NDX 20-day realized vol > 35%, or when VIX closed above VIX3M the prior day |
| Sizing | About 1% of $45,000 per entry, max 2%; open risk cap 20%; max 5 spreads per side, 10 total; 30 minutes between entries on one side |
| Drawdown overlay | Halve per-side cap below 10% drawdown; halt new entries below 15% (switched off in research runs) |
| Fills | Entry at mid credit minus $0.01; stops pay the full bid/ask; gap stops fill at the post-gap price |
| Stop | Close when the spread mark reaches 2x the credit, checked every 5 minutes from 09:35 |
| Profit target | None (0) by default |
| Time exit | Close at 15:30 on expiry day |
| Settlement | Never held into settlement in the spec; a variant lets a no-bid short at least 1% OTM expire |

## Parameters
tsf_fast 14, tsf_slow 26, MACD 12/26/9, entry 09:45-15:45 every 15 min, target_dte 7 (5-9), short_delta 0.10, width_pct 0.70, min_credit_pct 0.04, stop_mult 2.0, expiry_close 15:30, vol_gate 35 (NDX RV20 %), term_gate VIX > VIX3M, cooldown 30 min, max open 5 per side / 10 total.

## What our data can test
- QQQ 15-minute signals: NO. We have QQQ daily only. The signal needs intraday QQQ bars.
- NDX realized vol: proxy with QQQ daily closes (DEFAULT ours).
- VIX3M: NO. Not in our data. The term gate cannot be applied without adding Cboe VIX3M history.
- Option prices: modeled only, and the source already has real bid/ask, which beats any model we have.
- A SPY transplant (same rules on SPY 1-minute) is testable for the signal, but it is a different strategy.
- Overall: no for the stated rule; partly as a SPY transplant.

## Fit to a $60 max loss
- Width about 0.7% of spot is several dollars on QQQ at its recent price levels [Likely], so max loss is hundreds of dollars. Does not fit.
- A $1-wide 10-delta weekly spread fits only if the credit is at least $0.41 (max loss = (1 - credit) x 100 + $0.16). A 10-delta weekly short leg on a $1 spread pays far less than that [Likely]. Does not fit.
- Verdict: cannot fit $60.

## Variants worth testing (chosen before any result)
No QQQ variant: the source already ran this family on real quotes and found no edge, and our modeled prices cannot improve on that. One transplant only:
1. SPY transplant, put side only, 15-minute TSF + MACD trend, $1 wide, 10 delta, 7 days, 2x stop, against the same structure entered with no signal: checks whether the trend signal adds anything on 26 years of SPY. Research only, it does not fit $60.

## Red flags
- The author's own finding: the signal adds nothing per trade and costs swamp the gross edge.
- Every reported row is in-sample (2016-2025 tuning window); the holdout was never opened.
- Paid, non-shareable data (ThetaData); results cannot be reproduced here.
- The 45-day "positive" row depends on exiting exactly at mid.
