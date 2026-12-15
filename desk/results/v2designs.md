# v2designs result (2026-12-15)

Verdict: both pre-registered designs failed on design data (2005-2017). No finalist, so validation, holdout, gate 8 and gate 9 were never run. Nothing goes to paper or real money. [Certain]

Spec: desk/specs/v2_designs.md (written 2026-12-14, unchanged). Code and outputs: desk/lab/strategies/v2designs/. 16 variants in desk/registry.csv.

## How it was run
- Engine in "adopted" mode: v2 surface for IWM, v1 for SPY (PREREG 2026-12-15 amendment). The spec was written before that verdict and said "v2 surface for pricing". The later amendment wins, so SPY is priced on v1. The H1 gate still uses the v2 ATM formula for both tickers, as the spec defines it.
- Entries and exits at the 16:00 close with that day's VIX close. Path scaled to the 2026-12-11 close with $1 strikes. Conservative fills, $0.04 per contract per leg, no exit fee when held to expiry.
- Stages committed in order: H1 thresholds, H1 signal, H1 option stage, then H2 signal.

## H1, short iron fly on monthly expiries
Gate thresholds (r = v2 ATM IV / rv20, frozen from 2005-2017 inputs before any P&L): SPY T-1 p33 0.891, p50 0.975; SPY T-5 0.961, 1.045; IWM T-1 0.888, 0.984; IWM T-5 0.956, 1.041.

Signal stage (mid credit minus realized payout, against entry cost plus $0.16): only H1-I1-33 cleared it ($9.96 edge against $8.45 needed, t 1.71). So the option stage ran.

Option stage, design, per fly:
| Variant | n | Mean | Win | t | Mean at cost x1.5 |
|---|---|---|---|---|---|
| S1-0 (baseline) | 155 | +$2.31 | 32% | 0.37 | -$1.90 |
| S1-33 | 103 | -$1.66 | 26% | -0.21 | -$6.40 |
| S1-50 | 77 | -$5.45 | 25% | -0.65 | -$10.52 |
| S5-0 (baseline) | 153 | -$20.17 | 14% | -3.26 | -$28.55 |
| S5-33 | 103 | -$14.16 | 17% | -1.72 | -$22.71 |
| S5-50 | 77 | -$3.43 | 21% | -0.32 | -$11.81 |
| I1-0 (baseline) | 156 | +$1.28 | 33% | 0.29 | -$1.75 |
| I1-33 | 104 | +$1.51 | 34% | 0.26 | -$1.88 |
| I1-50 | 78 | -$0.38 | 31% | -0.05 | -$4.00 |
| I5-0 (baseline) | 156 | -$5.87 | 25% | -1.05 | -$11.27 |
| I5-33 | 104 | -$8.44 | 24% | -1.27 | -$14.24 |
| I5-50 | 78 | -$8.27 | 26% | -1.10 | -$14.08 |
Max loss $59.32 on every variant. 4 months skipped because no wing width fit $60.

Finalist rule needs a positive mean at cost x1.0 and x1.5. None qualified.

What it says:
- 1-day short-dated vol is slightly overpriced at the mid. Realized payout was 93-94% of the mid credit on T-1 ungated, for both tickers (t about 2). The bid/ask on four legs eats almost all of it. [Likely]
- The IV/RV gate did not help. On SPY it made results worse. [Likely]
- T-5 lost clearly on SPY (t -3.26 ungated). This matches the spec's expectation. [Certain]

## H2, turn of the month bull call spread
Signal stage, design 2010-06 to 2017-12 (share of windows where the expiry close beat the long strike by $0.50):
- SPY: window 55.1% (n 89) vs random days 49.3% (n 1,334). That is +5.8 points against a 7.6-point entry cost. Fail.
- IWM: window 41.8% (n 91) vs random days 48.6% (n 1,364). That is -6.8 points, the wrong direction. Fail.
Per the spec the hypothesis stops here. The option stage was not run.

## Not done
- No validation or holdout look at either design, so those periods stay unused for any future family.
- Gate 9 real-bar lookups were not needed.
