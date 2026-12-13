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
- SPY timezone fix (engine, 203539e): every SPY stage was re-run on the fixed engine. No selection changed: the same two signals went on, and the best SPY option variant has design t 1.20 (H1 SPY 2-wide hold, +$8.51). IWM/QQQ rows were identical (daily data only).

## Finalists (chosen on design data only, written here before validation was run)
Rule: n >= 60, mean > 0 at cost x1.0 and x1.5, mean above its random-direction baseline; top 4 by design t, at most 2 per hypothesis.

| # | Variant | Design n | Win | Mean | t | x1.5 mean | Random-direction mean |
|---|---|---|---|---|---|---|---|
| F1 | H1 IWM bull call 2-wide, after a -1.5% day, take profit at 2x debit | 150 | 57% | +$19.05 | 4.09 | +$19.10 | +$8.12 |
| F2 | H1 IWM bull call 2-wide, after a -1.0% day, take profit at 2x debit | 215 | 53% | +$15.83 | 4.00 | +$15.61 | +$8.36 |
| F3 | H2 IWM bull call 2-wide, opex week, hold to expiry | 156 | 36% | +$14.90 | 2.53 | +$14.27 | +$5.57 |
| F4 | H5 IWM bull put credit 2-wide, after a -1.5% day, hold to expiry | 134 | 37% | +$15.18 | 2.18 | +$12.16 | +$4.67 |

Warning written before validation: all four are IWM, and the random-direction IWM 2-wide spreads are also positive in design. That suggests the engine prices IWM options too cheaply for 2005-2017 (its IWM level was fit on one month of 2026 quotes). The signal-stage check agrees: IWM's realized 4-day move averaged 1.13 implied standard deviations, against 0.80 if the model were fair. Part of the finalists' edge is likely a pricing artifact.

## Design results in brief (all 60 option variants in the registry)
- SPY and QQQ: no variant reached design t 1.2 (SPY best 1.20, QQQ best 0.59). QQQ lost in 16 of 18 variants.
- H3 iron butterfly (variance premium): SPY lost in every gate (-$2 to -$7 per trade after the fix); four legs of bid/ask eat the premium.
- H4 limit at mid (SPY): fills 56-70% of the time; the fills are adversely selected, so the mean is no better than paying the ask (nochase +$3.44 to +$5.99 vs +$8.51 for the conservative SPY 2-wide hold). The chase version breaks the $60 cap (up to $92).
- Holding to expiry vs take-profit: about the same on average; TP raised the win rate (53-57% vs 38%).
- 2-wide beat 1-wide in 13 of 14 SPY/IWM bull pairs, as lower friction per dollar of risk predicts (IWM 2-wide also gains from the pricing bias).

## Validation and holdout (engine prices, run once)
| | Validation 2018-22 n / mean / t / x1.5 | Holdout 2023-26 n / mean / t / x1.5 | Verdict (engine) |
|---|---|---|---|
| F1 | 103 / +$17.31 / 2.57 / +$12.75 | 75 / +$22.68 / 2.90 / +$18.93 | pass |
| F2 | 136 / +$19.77 / 3.37 / +$14.64 | 120 / +$18.34 / 2.98 / +$15.50 | pass |
| F3 | 60 / -$9.65 / -1.03 / -$10.62 | not run | fail validation |
| F4 | 94 / +$11.38 / 1.25 / +$6.26 | 68 / +$3.67 / 0.35 / -$1.02 | fail holdout (x1.5 negative) |

Engine-only bankroll (out-of-sample trades, 1,000 bootstrap paths from $1,000, one contract): F1 0.0% of paths unable to trade, median end $4,525; F2 0.1%, median $5,912. Worst drawdown on the real sequence $362 (F1) and $320 (F2), under $400. These numbers inherit the pricing bias below and should not be used.

## Amendment gates (PREREG 8 and 9), F1 and F2
Gate 8, excess over the same trade in a random direction (engine prices; 2005-06-10 split-day trade removed):
| | Design+validation n / excess / t | Validation t | Holdout excess / t |
|---|---|---|---|
| F1 | 252 / +$10.06 / 3.17 | 1.55 | +$12.84 / 2.10 |
| F2 | 350 / +$8.26 / 3.12 | 2.04 | +$8.18 / 1.63 |
Passes on design+validation, but the random-direction trade itself made +$8 to +$10, which is the pricing bias.

Gate 9, real expired-option bars (Robinhood get_option_historicals), 32 trades sampled at random (seed 20261213) from the 242 unique F1/F2 trades of 2020-2026:
- Pricing convention: daily opens are unusable (many 0.01 prints, open equal to close in 2020 bars), so both real and engine prices use entry at the entry-day close, same strikes, take profit at a daily close at 2x debit, else settle at intrinsic. Real prints are last trades, not quotes. Costs on top of each print: (a) the engine's fitted IWM half-width (from 644 real IWM quotes), (b) harsh max($0.02, 5%).
- Results, all 32: engine +$20.52 (t 1.84); real fitted cost +$5.04 (t 0.40, median -$31, 47% wins); real fitted x1.5 +$2.55; real harsh -$9.45.
- F1 subset (22): real +$5.72, harsh -$11.78. F2 subset (27): real +$4.17, harsh -$10.96.
- Only 12 of 32 trades had a real debit within the $60 cap at the close; on those, real P&L was -$5.61.
- The real spread mid was $0.079 above the engine on average ($0.13 on cap-compliant trades).
- Contracts: 4 engine expiries (Mon/Wed 2020-2021) were not listed; 10 of 32 trades used the next real expiry. Instruments for all 32 trades were found; no trade lacked bars. The sample stops at 2023-05 (32 of 60 planned) because each contract needs its own lookup.

## IWM pricing bias (diagnosis)
- 12/11/2026 snapshot (calibration month): engine IWM IV is fair to slightly rich (real minus model -1.8 points at 12/18, -0.6 at 12/31). The bias is not in the fit month.
- History: IWM realized vol ran 1.0-1.4x VIX in most years (out/iwm_vs_spy_realized_vol_by_year.txt), while the engine prices IWM ATM vol at about 0.8x VIX x term factor. Real 2021-2025 ATM IWM calls traded 1.17x to 2.2x the engine price (out/real_price_spotcheck.csv). In late 2026 IWM vol was only 1.02x SPY's, against 1.05-1.77x in 2006-2026 yearly figures, so a one-month fit underprices IWM in most of history.
- Signal stage agreed: IWM's realized 4-day move was 1.13 implied sd vs 0.80 fair.

## Data problems found
- IWM daily file: false -50%/+99% bar pairs in 2000 and Feb-Mar 2005, and the June 2005 2:1 split is not adjusted. One finalist trade (2005-06-10) came from the split day and was removed in gate 8.
- Engine expiry calendar: IWM is treated like SPY, but IWM had no Monday/Wednesday expiries in 2020-2021 and no Tuesday/Thursday through at least 2023-05. 179 of 256 F2 trades from 2018 used non-Friday expiries.
- Second source for IWM closes: not found (Stooq blocked by the network policy; prices_multi.csv is also Robinhood).

## Verdict
No strategy in this family passes. F1 and F2 passed validation and holdout on the engine, but they fail gate 9: on real option prices the edge shrinks from about +$20 to about +$5 per trade (t 0.4), is negative at harsh costs, and is negative on the trades that fit the $60 cap. Most of the engine edge was the IWM pricing bias. Nothing here justifies paper or real money.

## Caveats
- 32 real-priced trades is a small, clustered sample (2020-2023, many in volatile 2022); the real result could be anywhere from about -$20 to +$30 per trade.
- Real daily closes are last trades at unknown times, not simultaneous quotes; spread prices from them are noisy.
- Over 80 variants were tried; anything near t 2-3 is expected by chance.
- Fat left tail: every finalist loses the full debit about 45% of the time; wins come from a few volatile years (2020 is the top year for F1, F2 and F4).
- Not done: Black-Scholes RV20 x 1.0/1.2/1.4 reprice (superseded by the real-bar test), share of all configurations positive out of sample (validation was run for finalists only, per PREREG).
