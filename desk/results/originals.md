# Originals family: results (2026-12-13)

Spec (pre-registered, committed 5e50591 before any test): desk/specs/claude_originals.md.
Scripts: desk/lab/strategies/originals/. Registry: desk/results/originals_registry.csv (every variant).

## Question
Can a rule built around the friction problem (bid/ask $9-17 per 1-wide SPY spread, docs/findings.md) make money on SPY/QQQ/IWM with max loss <= $60 per trade, defined risk?

## Method
- Prices: desk/lab/engine.py (calibrated surface, no-look-ahead VIX estimate). Conservative fills (ask for buys, bid for sells, $0.04 per leg each way). Cost x1.0 and x1.5. Hold-to-expiry settles at intrinsic with no exit fee.
- Signal at the close of day t; entry on t+1 (SPY 10:07 ET, QQQ/IWM at the open). Exits checked at daily closes. One position at a time per variant, so overlap = 1.
- Design 2005-2017, validation 2018-2022, holdout 2023+ (PREREG).
- Variants tried: 26 signal-stage rows, 54 option-stage variants, 6 H4 limit-at-mid variants. More than 20, so the t bar is 3.0.

## Finalists (chosen on design data only, written here before validation was run)
Rule: n >= 60, mean > 0 at cost x1.0 and x1.5, mean above its random-direction baseline; top 4 by design t, at most 2 per hypothesis.

| # | Variant | Design n | Win | Mean | t | x1.5 mean | Random-direction mean |
|---|---|---|---|---|---|---|---|
| F1 | H1 IWM bull call 2-wide, after a -1.5% day, take profit at 2x debit | 150 | 57% | +$19.05 | 4.09 | +$19.10 | +$8.12 |
| F2 | H1 IWM bull call 2-wide, after a -1.0% day, take profit at 2x debit | 215 | 53% | +$15.83 | 4.00 | +$15.61 | +$8.36 |
| F3 | H2 IWM bull call 2-wide, opex week, hold to expiry | 156 | 36% | +$14.90 | 2.53 | +$14.27 | +$5.57 |
| F4 | H5 IWM bull put credit 2-wide, after a -1.5% day, hold to expiry | 134 | 37% | +$15.18 | 2.18 | +$12.16 | +$4.67 |

Warning written before validation: all four are IWM, and the random-direction IWM 2-wide spreads are also positive in design. That suggests the engine prices IWM options too cheaply for 2005-2017 (its IWM level was fit on one month of 2026 quotes). The signal-stage check agrees: IWM's realized 4-day move averaged 1.13 implied standard deviations, against 0.80 if the model were fair. Part of the finalists' edge is likely a pricing artifact.
