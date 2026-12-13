# sam-bateman/vrp-harvesting-study

## Source
- Repo: https://github.com/sam-bateman/vrp-harvesting-study (commit d802924, 2026-07-11)
- Read 2026-12-13 by shallow clone (read only, nothing run): README.md, src/vrp/strategies/strategy_b.py (to fill the gaps the README leaves), src/vrp/util/vrp_signal.py, src/vrp/util/bs.py (strike-from-delta only).
- Our own prior work: backtests/vrp_study/PLAN.md (pre-registration, 2026-11-23) and backtests/vrp_study/summary.md.
- License: no LICENSE file. All rights reserved by default. No code copied; rules described in our own words.

## Claimed result
- Strategy B put spread (short -0.30 delta / long -0.10 delta, monthly SPX): train 2013-2018 Sharpe +1.22, test 2019-2024 Sharpe +0.54; annual return 4.0% / 2.6%; max drawdown -4.1% / -9.2%.
- Strategy C (B gated on prior month-end VIX minus 20-day realized vol at or above a threshold): the train-chosen +1 vol point gate gave test Sharpe +0.49 vs +0.54 ungated. The gate fails out of sample; the author says so.
- All three tail overlays fail out of sample.
- In/out-of-sample: yes, train/test split with no test tuning. Prices are synthetic Black-Scholes with VIX as the vol for every strike.

## What is already known here (backtests/vrp_study/summary.md, pre-registered in PLAN.md)
- (A) Study structure on SPY, 1993-2026, 120 OOS months (2016-11 to 2026-10): OOS mean positive at all four IV settings (+$16.70 to +$157.53 per spread) so it passed the letter of the rule, but t-stats 0.3-2.9, mean return on max loss -0.8% at IV = realized x1.0, and a random-direction spread did about as well (+$83.76 vs +$83.15 at x1.2). The "edge" is mostly the assumed IV-over-realized premium.
- (A36) Fixed 3.6% strike gap: FAIL (OOS mean -$8.23 at x1.0).
- (B) Sized to $45 max loss: FAIL. 1 of 4 IV settings positive; only 32-47 of 120 OOS months could be traded after costs.
- Calibration, one month (2026-10, real SPY 747/706 put prints, not quotes): VIX pricing overstated the credit by 27-38%. n = 1.
- Strategy C gate: raised the OOS mean only under VIX pricing; lowered it under all three realized-vol settings.
- Conclusion on record (docs/findings.md section 6): no edge at a $45 cap; the full-size positive result rests on the IV assumption.

## Rules (from README plus strategy_b.py)
| Item | Rule | Source status |
|---|---|---|
| Ticker | SPX (synthetic); our test used SPY as SPX/10 | stated |
| Entry day/time | First trading day of each calendar month, at that day's close | code (README: "monthly") |
| Expiry | A fixed 30 calendar days from entry (calendar-month cycle, not the third-Friday expiry) | code |
| Short strike | Strike solved from Black-Scholes so that put delta = -0.30, using VIX as vol and r = 0; not rounded to a listed strike | code |
| Long strike | Delta -0.10 by the same method | code |
| Width | Whatever the two deltas give; at S=100, IV 20% about 3.6 points (study) | derived |
| Filters | Strategy B: none. Strategy C: trade month N+1 only if month N's closing VIX minus 20-day close-to-close realized vol is at or above the threshold | stated |
| Profit target | None | code |
| Stop | None | code |
| Time exit | Closed at the last trading day before the next month's first trading day, at the mark (so a few days before the nominal 30-day expiry) | code |
| Settlement | Not held to settlement in the code; marked to model value at the close day | code |
| Costs | 5% of gross premium (both legs) round trip, half at open, half at close | stated |
| Capital | Return measured on the short strike (cash-secured) | code |

Note: our PLAN.md assumed expiry = last trading day of the month and hold to intrinsic. The code closes at the mark one cycle later, which is nearly the same horizon. The difference is small but recorded here.

## Parameters
target_delta -0.30, long_put_delta -0.10, maturity_days 30, tc 5% of gross premium, r 0, VIX as IV, Strategy C threshold +1 vol point (train-chosen), RV window 20 days.

## What our data can test
- Already tested (above). SPY daily and VIX daily cover it fully; option prices modeled.
- New information would need real option prices, not more modeled runs.
- Overall: yes, and done.

## Fit to a $60 max loss
- Study structure: average max loss $1,715-2,308 per spread on SPY OOS. Does not fit.
- $1-wide at -0.30 delta, monthly: fits if the credit is at least $0.41 (max loss = (1 - credit) x 100 + $0.16). How many months reach that at $60 instead of $45 is not measured ("not found").
- Verdict: the study structure cannot fit $60; a $1-wide version is the narrow trade this lab has repeatedly found to lose to costs.

## Variants worth testing (chosen before any result)
1. (B) rerun at a $60 cap instead of $45, same rules and costs: the only change since the 2026-11-23 test is the risk cap; it shows how many more months become tradable.
2. Real-price check of (A) on Robinhood option historicals (expired-contract OHLC, per our 2026-11-30 note) for 2025-01 onward: the study's weakness is synthetic pricing, and only real prices test it.

## Red flags
- Synthetic pricing with one vol for every strike ignores skew; our one-month check found the credit overstated by 27-38%.
- Feb 2018 falls in the training window (author says so). Many variants tried (author says so).
- The OOS decade was a strong bull market, which favours put sellers.
- Fat left tail: OOS return skew -2.0 to -2.7; one loss erases about 8-10 wins (our test).
