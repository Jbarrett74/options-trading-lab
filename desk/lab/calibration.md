# Lab engine: data coverage and pricing-model calibration

Built 2026-12-13. Code: `engine.py` (loader, pricer, simulator), `calibrate.py` (fit and error report),
`test_engine.py` (run `python3 -m pytest -q desk/lab/test_engine.py`, 13 tests pass). Fitted parameters are in
`data/model_params.json`, per-quote fit results in `data/calib_quotes.csv`, and the error table in `data/calibration_errors.csv`.
Every backtest built on this engine should quote the error table below, as PREREG requires.

## 1. Data coverage (`desk/lab/data/`)

| Series | File | Range | Rows | Notes / gaps |
|---|---|---|---|---|
| VIX daily | `backtests/vrp_study/prices_spy_vix.csv` + `vix_daily_rh.csv` | 1993-01-29 .. 2026-12-11 | 8,526 used | FMP through 2026-11-20 (forward-filled on missing days), Robinhood after. The Robinhood bar labeled 2026-10-21 actually holds 10-22's values, so it was removed. The Robinhood file covers 2026-10-01 .. 12-11 (49 rows). |
| VIX9D, VIX3M | none | not found | 0 | `get_indexes` lists only VIX and SPX. |
| SPY daily | `spy_daily.csv` | 2000-01-03 .. 2026-12-11 | 6,776 | OHLV are Robinhood split-adjusted bars. **The close comes from FMP through 2026-11-20 and from Robinhood after that** (`close_src` column). 426 Robinhood closes differed from FMP by more than $0.005 and 125 by more than $0.25. Where the 1-minute data could settle the difference, FMP agreed with it in 117 of those 125 cases. Example: on 2008-11-20 Robinhood shows 81.00, FMP 75.45, last 1-minute bar 75.95. On 5 rows the high/low was widened to contain the FMP close. |
| QQQ daily | `qqq_daily.csv` | 2000-01-03 .. 2026-12-11 | 6,776 | Robinhood, split-adjusted. **Not cross-checked.** There is no second source, and the Robinhood close errors found for SPY may also exist here. |
| IWM daily | `iwm_daily.csv` | 2000-05-26 .. 2026-12-11 | 6,675 | The 101 interpolated rows before IWM's first real bar were dropped. Not cross-checked, as for QQQ. |
| SPY 1-minute | `backtests/spy_1min/data/candles_1m.csv.gz` (53 MB, gitignored, not copied) | 2000-01-03 .. 2026-04-09 | | This is the existing repo file. |
| SPY 5-minute | `spy_5min.csv` | 2026-04-01 .. 2026-12-11 | 13,770 bars, 177 sessions | Robinhood, timestamps in UTC. The engine uses it from 2026-04-10 on. The only short session is 2026-11-27 (half day). |
| SPY intraday, combined | `data/cache/spy_intraday.npz` (built on first use, gitignored) | 6,739 sessions | | 37 daily sessions have no intraday bars. For those, `load_days` gives `entry = NaN` and `has_intraday = False`. |
| QQQ, IWM 5-minute | `qqq_5min.csv`, `iwm_5min.csv` | 2026-09-14 .. 2026-12-11 | 4,956 bars each | Saved for reference only. **The engine uses daily data only for QQQ and IWM.** |
| Chain snapshot | `chain_snapshot_2026-12-11.csv` | Friday 12/11 close values, quoted 16:14-16:25 ET | 474 | **SPY:** expiries 12/14, 12/18, 12/31 and 1/22, strikes 649/650 to 740 (about -8% to +5%). 38 SPY contracts (strikes 661-664 and 666-668 in 3 expiries) returned no quote: not found. **QQQ:** 12/18 and 12/31, strikes 625-649 (-2.6% to +1.2%). **IWM:** 12/18 and 12/31, strikes 250-274 (-4.8% to +4.3%). The quotes are after-hours, so `spot_parity` (SPY 706.90) is the right spot, not the 4 pm close (705.29). Robinhood's `iv`/`delta` fields use the 4 pm close, so call and put IVs disagree; they are not used. |
| Events | `data/reference/events_calendar.json` | 2022-01 .. 2027-12 | | Covers FOMC, CPI and jobs reports. **Before 2022 the dates are not found,** and `events()` returns `[]` for them. |

### Expired option bars (`get_option_historicals`)

| Contract | Result |
|---|---|
| SPY 2026-11-20 700P | Real 30-minute intraday bars (11/19) |
| SPY 2025-06-20 600C/600P | Daily bars (the 6/19 holiday is missing) |
| SPY 2024-06-21 540C | Daily bars |
| SPY 2024-12-20 590P | Weekly bars from 2021-12. The 5-minute bars for 2024-12-18 are all interpolated, so there is no real intraday data. |
| SPY 2022-06-17 380P | Weekly bars from 2020-05 |
| SPY 2019-06-21 290P | Daily bars, but open == close every day. The weekly series has junk 0.01 bars after expiry, into 2020-08. |
| SPY 2018-06-15 275P | Daily bars, open == close |
| SPY 2017-06-16 240P | Instrument not found |

Summary:
- Expired-contract **daily trade-price bars go back to 2018.**
- Before about 2020 the open field equals the close, so treat it as unreliable.
- Real intraday option bars exist only for recent 2026 contracts.
- **There are no historical bid/ask quotes.** These bars could be used to spot-check model mids from 2018 on; that has not been done yet.

## 2. Model

- **Rates.** r = 4.0% flat for all years. Dividend yield q: SPY 1.2%, QQQ 0.6%, IWM 1.2%, continuous.
- **Pricing.** European Black-Scholes on the forward F = S·e^{(r-q)T}, with T in calendar years for discounting and carry. Early exercise is ignored.
- **Variance clock.** τ (in sessions) = (1 − w_on)·(fraction of today's 390-minute session left) + (number of later sessions up to and including expiry). Each later session includes the overnight or weekend gap before it, and w_on is the fitted overnight share. Volatility is annualised on 252 sessions. Full-day holidays after 2026-12-11 are listed in `engine.FUTURE_HOLIDAYS`. Half days are treated as full days.
- **VIX input, without look-ahead.** VIX_est = (previous session's VIX close)·(S/previous close)^β. β was fitted by regressing daily Δln VIX on Δln SPY, 2005-2026 (n = 5,519, R² = 0.53, residual sd 0.052). The calibration and every backtest use the same estimator, so the reported error already includes VIX-estimation error. For QQQ and IWM the ticker's own move stands in for the SPY move.
- **IV surface.** With x = ln(τ/21):
  - σ_atm = VIX_est/100 · level[ticker] · exp(b_term·x + b_term_vix·x·ln(VIX_est/20))
  - z = ln(K/F)/(σ_atm·√(τ/252)), the moneyness in standard deviations
  - σ = σ_atm·(1 + s1'·z + s2·z²), with s1' = s1 + s1_term·x and s2 = s2_put for z < 0, s2_call for z > 0
  - Beyond the parabola's turning point the wings are held flat, so far call verticals cannot go negative. The multiplier is clipped to [0.4, 3].
- **Fit.** `scipy.optimize.least_squares` with soft-L1 loss (scale $0.05), run on the dollar error of OTM mids in the training dates.
- **Half bid/ask width** (per ticker): h = h0 + h1·mid + h2·mid·|z| + h3·√mid/√τ, floored at $0.005. It is fitted with soft-L1 on all training quotes, with coefficients kept non-negative. Modeled bid = floor((mid − h·cost_mult)·100)/100 (never below 0). Modeled ask = ceil((mid + h·cost_mult)·100)/100 (at least 0.01).
- **Fees** are $0.04 per contract per leg each way, multiplied by cost_mult. There is no exit fee when a position settles at expiry.

### Fitted parameters (`data/model_params.json`)

| Parameter | Value | | Parameter | Value |
|---|---|---|---|---|
| beta_vix | -4.738 | | s1 | -0.299 |
| level SPY / QQQ / IWM | 0.778 / 1.164 / 0.796 | | s2_put / s2_call | -0.030 / 0.085 |
| b_term | -0.050 | | s1_term | -0.041 |
| b_term_vix | -0.151 | | w_on (overnight share) | 0.458 |

Half width, as h0 + h1·mid + h2·mid·|z|; h3 fitted to about 0 for all three tickers:

| Ticker | h0 | h1 | h2 |
|---|---|---|---|
| SPY | 0.000 | 0.0069 | 0.0066 |
| QQQ | 0.0155 | 0.0058 | 0.0050 |
| IWM | 0.0053 | 0.0070 | 0.0027 |

## 3. Quotes used and the holdout

There are 3,313 real Robinhood quotes, all 0-45 DTE, at least 15 minutes before expiry, with |ln K/S| < 0.15 and ask > bid.

By source:

| Source | Quotes | Notes |
|---|---|---|
| `paper_trading/gex/*.csv` | 2,606 | Quote time from `updated_at`, dropping rows more than 5 minutes from the file median. The 12-07 files use 16:00 ET and 12-10 SPY uses 10:08 ET. The IWM and QQQ 11-11 files were skipped because their quote time was not found. |
| `paper_trading/log.csv` | 233 | Legs written in the form "732P b/a" |
| Snapshot | 474 | |

By ticker: SPY 1,839, QQQ 830, IWM 644. There are 22 quote dates, 2026-11-11 .. 12-11. Spot comes from put-call parity for the gex files and the snapshot, and from the log text or the 5-minute bar for log quotes.

**Holdout (never used in fitting):** every 3rd quote date, which gives 2026-11-12, 11-17, 11-20, 11-25, 12-01, 12-04 and 12-09. That is 778 quotes, with QQQ and IWM included. The remaining 2,535 quotes are for training; 12-11 is kept in training.

## 4. Error table (dollars per share, × 100 for one contract)

DTE is in calendar days. Spreads are all same-time pairs of quoted strikes. "Nat" is the conservative price: buy at ask, sell at bid. In the model, the conservative price is built from the modeled bid/ask.

**Held-out dates:**

| DTE | legs | leg mid MAE | leg mid bias | 1-wide n | 1-wide mid MAE | 1-wide mid p90 | 1-wide nat MAE | 1-wide nat median | 1-wide nat MAE, OTM legs | 5-wide n | 5-wide mid MAE | 5-wide mid p90 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 70 | 0.40 | +0.36 | 43 | 0.068 | 0.089 | 0.081 | 0.08 | 0.098 | 56 | 0.21 | 0.42 |
| 1-2 | 228 | 0.60 | +0.30 | 84 | 0.061 | 0.098 | 0.257 | 0.08 | 0.078 | 168 | 0.16 | 0.29 |
| 3-7 | 438 | 0.87 | -0.56 | 74 | 0.048 | 0.084 | 0.133 | 0.08 | 0.088 | 164 | 0.14 | 0.29 |
| 8-14 | 26 | 0.96 | -0.59 | 5 | 0.095 | 0.164 | 0.360 | 0.18 | 0.050 | 8 | 0.19 | 0.42 |
| 15-30 | 16 | 0.40 | -0.29 | 3 | 0.011 | 0.019 | 0.103 | 0.10 | 0.110 | 5 | 0.10 | 0.17 |
| 31-45 | 0 | not found | | 0 | not found | | | | | 0 | not found | |
| **all** | 778 | 0.74 | -0.22 | 209 | **0.058** | 0.088 | 0.177 | 0.08 | 0.086 | 401 | **0.158** | 0.33 |

**Training dates, in-sample (for comparison):**

| DTE | legs | leg mid MAE | 1-wide mid MAE | 1-wide nat MAE | 1-wide nat MAE, OTM | 5-wide mid MAE |
|---|---|---|---|---|---|---|
| 0 | 200 | 0.17 | 0.038 | 0.114 | 0.051 | 0.18 |
| 1-2 | 961 | 0.29 | 0.046 | 0.133 | 0.046 | 0.15 |
| 3-7 | 968 | 0.42 | 0.031 | 0.151 | 0.039 | 0.12 |
| 8-14 | 108 | 0.78 | 0.080 | 0.128 | 0.059 | 0.28 |
| 15-30 | 237 | 0.60 | 0.040 | 0.386 | 0.044 | 0.15 |
| 31-45 | 61 | 0.53 | 0.041 | 0.365 | 0.099 | 0.10 |
| all | 2,535 | 0.39 | 0.042 | 0.170 | 0.046 | 0.14 |

How to read this:
- **Held-out 1-wide spreads:** the mid is off by about $0.06 per share ($6 per contract) and the conservative price by about $0.08-0.09 when both legs are OTM.
- **Held-out 5-wide spreads:** the mid is off by about $0.16 ($16 per contract).
- Single legs are off by much more ($0.74 held out). The level error mostly cancels inside a spread. Level errors are dominated by days when VIX_est was wrong. Mean SPY OTM-leg error by date ranges from -$1.66 (11-20, VIX 35.9) to +$0.99 (11-30).
- The nat MAE across all strikes is inflated by deep-ITM legs with very wide real quotes (for example, after-hours IWM calls quoted 12.44/14.99). For OTM legs it is $0.05-0.10.

## 5. Known biases and limitations

1. **VIX-driven level.**
   - The surface follows one number (VIX_est). Days when VIX moved against the prior-close estimate show mean level errors of $0.5-1.7 per leg.
   - Single-leg trades (for example, long calls) carry this full error. Spreads carry much less.
2. **VIX applied to 0DTE and 1DTE.**
   - VIX is a 30-day measure. Short-dated vol here comes from the term factor and the fitted overnight share w_on = 0.46.
   - Held-out 0DTE leg mids are biased **+$0.36** (model too expensive near ATM).
   - Far-OTM 0DTE wings are **underpriced**. For example, the 12/04 0DTE 710P at 10:08 ET was modeled at 0.004 against a real 0.08/0.09. So 0DTE credit spreads far out of the money will look better in the backtest than they were.
3. **Calibration period.**
   - All quotes come from 2026-11-11 .. 12-11, when VIX_est was 17.5-36.3. The skew and term structure are assumed constant over 2005-2026.
   - The ticker level multipliers (SPY 0.78, QQQ 1.16, IWM 0.80) are fit from one month, and older periods (QQQ in 2008, for example) may differ.
   - 31-45 DTE has no held-out quotes, and 8-30 DTE has few. Errors there are least certain.
4. **No SPY options before 2005-01-10.** `expiry_listed()` returns False for those dates. Weekly expiries start dates in that function are approximate: Fridays 2010-06, Wednesdays 2016-02, Mondays 2018-08, Tuesdays and Thursdays 2022-11. The dates are not verified against an exchange record.
5. **Widths are modeled.**
   - There is no historical bid/ask, so 2005-2026 spreads are assumed to equal the 2026 Robinhood widths (as a function of price and moneyness).
   - Real spreads before about 2012 (with penny-pilot and nickel ticks) were wider. The cost_mult = 1.5 run is the guard for this, and it probably does not fully cover 2005-2009.
6. **Rates and dividends.** r = 4% flat for all years, while real rates were about 0% in 2009-2015 and 2020-21. This mostly affects call/put level, not 1-5-wide spreads. The dividend yield is flat, with no discrete ex-dates, and early exercise is ignored.
7. **Intraday path.**
   - SPY only: 1-minute bars to 2026-04-09, then 5-minute bars, so stops after that date are checked every 5 minutes.
   - Stops are checked on bar closes. A gap through the stop fills at the next bar's modeled price (gap risk is kept).
   - QQQ and IWM are checked on daily closes only, so intraday stops are not modeled for them.
8. **Data errors.**
   - Robinhood daily closes were wrong on about 125 SPY days, which were replaced with FMP closes.
   - QQQ and IWM closes are not cross-checked, so settlements for them may be wrong on some days (rate not found).
   - Settlement is at intrinsic on the daily close. These ETF options are American and PM-settled, so this matches the close, but after-hours moves before exercise decisions (pin risk) are not modeled.
9. **Events.** `events()` covers 2022 onward only. The model has no event-day vol bump (FOMC or CPI), so a short spread through an event is priced like any other day.
