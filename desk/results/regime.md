# Family: regime (gates)

Spec: desk/specs/AaronMontano99__whynot-lite.md. Scripts: desk/lab/strategies/regime/. Written 2026-12-13.
Read-only research. No orders were placed, cancelled or changed.

## Question
Do simple regime gates, decided before 10:00 ET from data up to the previous close, separate good days from
bad days for three plain SPY base trades? Can any gated trade pass PREREG.md?

## Method
- Base trades (base_trades.py), one per eligible session, entry 10:15 ET, priced with desk/lab/engine.py
  (calibrated model; buy at modeled ask, sell at modeled bid, $0.04 per contract per leg each way):
  - (a) put_debit: buy K put / sell K-1 put, K = SPY at 10:15 rounded. First listed expiry on or after the 5th
    session. Exit 15:55 ET of session +5 (or settle at the close if that is expiry). Overlap 5.
  - (b) call_debit: buy K call / sell K+1 call, same timing.
  - (c) put_credit0: 0DTE, sell K put / buy K-1 put at 10:15, settle at the close. Only days with a listed
    same-day expiry (engine.expiry_listed, approximate): third Fridays 2005-2010, Fridays from 2010-06,
    Wednesdays from 2016-02, Mondays from 2018-08, every day from 2022-11. Overlap 1.
  - Random-direction baseline: coin flip between the trade and its mirror (put vs call debit; put vs call 0DTE
    credit, call_credit0 computed only for this). Random-gate baseline: 1,000 circular shifts of the gate.
- Gates (gates.py, frozen in gates_frozen.json by design_fit.py, design data only, no P&L used): 23 gates,
  listed in gates.py. Thresholds are design-period terciles: VIX 13.62 / 19.06; VRP (VIX minus 20-day realized
  vol) 2.48 / 5.06; |prior-day return| 0.28% / 0.77%. Gates use daily data only, so the timezone fix below
  did not change them.
- HMM: own numpy Gaussian HMM, full covariance, the spec's 5 features, expanding z-scores, 60-row burn-in,
  8 restarts (seeds 7-14). Fitted once on 2005-2017 feature rows (3,271), then frozen (no 30-day refits, unlike
  the source). k chosen from 2-5: k = 5 had both the best BIC (26,282) and the best out-of-sample LL on the last
  20% (-2,240), so CALM_UP, CALM, CHOP, STRESS, CRASH. Labels by mean volatility feature. Forward-filtered only.
  Spec switching rules (takeover 0.70, confirm 3, cooldown 3, uncertain gap 0.15). A volatility-only 2-state
  HMM is spec variant 2.
- Gate for day d reads only the previous session's row; checked by truncating the data at d (same answer).
- t-stats use n / overlap. 23 gates x 3 trades = 69 tests (66 with at least 30 trades on each side), so the
  bar is t >= 3.

## Run 1 (void): wrong intraday times
The first run (commit 3a559f7) used the engine before the SPY 1-minute timezone fix (PREREG amendment
2026-12-13): the "10:15" entries were really about 2-3pm ET. Its finalists were all put_credit0 (above_sma20,
above_sma50, trend_all_up, vrp_low; above_sma20 had t_diff 3.87 and an ungated base of +$8.17, t 7.5). Its
validation and holdout were run once on that wrong data, and every one of them failed PREREG bar 1 (max loss
over $60 on about 92% of trades). Those outputs are kept in desk/lab/strategies/regime/v1_buggy_time/ for the
record only. The holdout period for put_credit0 has therefore been seen once, on wrong data.

## Run 2 (corrected engine): design 2005-2017, ungated base trades (design_base.csv)
| Trade | n | mean $ | median $ | win | t | mean x1.5 | max loss median / max | share max loss <= $60 |
|---|---|---|---|---|---|---|---|---|
| put_debit | 3,232 | -6.39 | -14.16 | 33% | -5.6 | -9.20 | 38 / 50 | 100% |
| call_debit | 3,232 | -9.59 | -4.16 | 45% | -7.8 | -12.80 | 59 / 70 | 53% |
| put_credit0 | 551 | +0.68 | +14.92 | 67% | +0.5 | +0.13 | 74 / 99 | 8% |

With correct 10:15 entries the 0DTE put credit spread's +$8 was gone: it is about zero.

## Run 2: design gates (all 69 rows in desk/lab/strategies/regime/design_gates.csv)
- No gate clears t >= 3 on any base trade, either for the inside mean (t_in) or for inside-vs-outside (t_diff).
- Debit spreads: every gate leaves both negative. Best separations: call_debit hmm5_switch_ok -8.28 inside vs
  -13.90 outside (t_diff 2.07); put_debit hmmvol_switch_ok -4.52 vs -8.19 (t_diff 1.62). Calm regimes lose less.
- put_credit0: best is above_sma20, +2.63 inside (n 372) vs -3.36 outside, t_in 1.54, t_diff 1.78.
- The HMM gates do not help the 0DTE credit spread (hmm5_switch_ok +0.23 inside vs +2.96 outside).
- PREREG amendment 8 (beat random direction and random days by t >= 2): no gate reaches t 2 on either.

## Run 2 finalists (written before the corrected validation was run)
Same rule as run 1, fixed in study.py: pairs with mean_in > 0 at x1.0 and x1.5 and mean_in > mean_out, ranked
by t_diff, at most 4. NONE clears the t >= 3 bar, so none can pass PREREG. They get one validation look as
information only. Why the list changed: the corrected prices removed most of the 0DTE credit spread's return, so
the earlier t_diff 3.87 fell to 1.78 and vix_low replaced above_sma50 in the top 4.

| # | Trade | Gate | design n_in | mean in | mean in x1.5 | mean out | t_in | t_diff | t vs rand dir | t vs rand days | clears bar |
|---|---|---|---|---|---|---|---|---|---|---|---|
| F1 | put_credit0 | above_sma20 | 372 | +2.63 | +2.08 | -3.36 | 1.54 | 1.78 | 1.75 | 1.14 | no |
| F2 | put_credit0 | vrp_low | 175 | +4.02 | +3.35 | -0.87 | 1.54 | 1.54 | 1.86 | 1.28 | no |
| F3 | put_credit0 | trend_all_up | 322 | +2.63 | +2.12 | -2.05 | 1.51 | 1.49 | 1.66 | 1.12 | no |
| F4 | put_credit0 | vix_low | 207 | +3.32 | +2.81 | -0.91 | 1.59 | 1.45 | 1.70 | 1.27 | no |

Validation rule (fixed): mean inside > 0 at x1.0 and x1.5, and inside > outside, in 2018-2022.
Holdout rule (tightened before validation, never loosened): opened only for finalists that clear the design bar
and pass validation. None clears the design bar, so the holdout will not be opened in run 2.
Known before validation: only 27 of F1's 372 design trades had max loss <= $60 (PREREG bar 1).

## Run 2 validation 2018-2022 (validation.csv; looked at once)
| # | Gate | n in | mean in | mean in x1.5 | mean out | t_in | t_diff | t vs rand dir | t vs rand days | rule |
|---|---|---|---|---|---|---|---|---|---|---|
| F1 | above_sma20 | 483 | +3.54 | +2.66 | -7.05 | 1.84 | 3.05 | 1.55 | 1.91 | pass |
| F2 | vrp_low | 271 | -0.33 | -1.43 | -0.02 | -0.12 | -0.09 | 0.31 | -0.07 | fail |
| F3 | trend_all_up | 375 | +4.92 | +4.14 | -5.33 | 2.30 | 3.18 | 1.48 | 2.36 | pass |
| F4 | vix_low | 108 | +2.66 | +2.12 | -0.61 | 0.71 | 0.79 | 0.93 | 0.74 | pass |

3 of 4 finalists were positive in validation. Holdout not opened (none cleared the design bar).

## PREREG check (prereg_checks.csv), design + validation
| | F1 above_sma20 | F3 trend_all_up |
|---|---|---|
| 1. max loss <= $60 | FAIL: 91% of trades over $60 (max $99) | FAIL: same |
| 2. n >= 100 | 855 | 697 |
| 3. positive in all three periods | holdout not opened | holdout not opened |
| 4. t >= 3 (design + val) | FAIL: 2.39 | FAIL: 2.75 |
| 5. positive at cost x1.5 | yes | yes |
| 6. worst drawdown < $400 from $1,000 | FAIL: $671 | FAIL: $544 |
| 8. beat random direction by t >= 2 | FAIL: 1.75 design, 1.55 validation | FAIL: 1.66, 1.48 |
| 9. real expired-option bars | not possible for 2018-2022 (5-minute bars interpolated) | same |

Bankroll, validation trades, $1,000, one spread, 1,000 bootstrap paths: F1 2.7% of paths could no longer trade,
median ending equity $2,758, median worst drawdown $625. F3 0.7%, $2,825, $503.
Only-trades-with-max-loss-<=-$60 subset: F1 n = 77 in design + val (mean +$5.99 design, +$12.00 validation),
F3 n = 62. Both below 100 trades, and this subset was not pre-registered.

Real-price spot check (real_price_spotcheck.csv): 0DTE ATM put spreads at 10:15, model mid credit vs real trade
prints: 2026-12-04 0.432 vs 0.46; 2026-12-08 0.417 vs 0.40. 2022-12-16 had no real intraday bars (all
interpolated). Two days only [Uncertain].

## Verdict
No gate passes. Nothing here supports real money.
- Debit spreads (a) and (b): no gate separates good days from bad well enough to matter. Every gated version
  still loses $4-15 per trade.
- 0DTE put credit (c): the ungated trade is about zero (+$0.68, t 0.5, design). Trend gates (SPY above its
  20-day average, or above all of 20/50/200) split it into a small positive inside and a loss outside. That
  held in validation (t_diff about 3), but the inside mean did not reach t 3, it did not beat a random
  direction by t 2, and about 91% of these trades risk more than $60.
- HMM (spec): no help on any base trade. It points the wrong way for the 0DTE credit spread, as the source
  author found for his own rules.
- Useful as a live gate only: above_sma20 / trend_all_up as a "do not sell 0DTE put spreads in a downtrend"
  filter. It is a loss-avoidance idea, not a passed strategy.

## Caveats
- Model prices, not real quotes. The held-out 1-wide 0DTE error is about $0.07 mid and $0.08 conservative
  ($7-8 per contract). That is bigger than the gated means ($2.6-4.9).
- Multiple testing: 69 gate x trade tests plus run 1. A t_diff of 3 is roughly what the best of 69 can reach by
  chance.
- Run 1 used wrong intraday times. Its holdout look was on wrong data, but the 2023+ put_credit0 period has
  still been seen once.
- 0DTE in design exists only on Fridays (and Wednesdays from 2016), 551 days. Expiry listing dates are approximate.
- Skew and fat tails: median +$15-28 against a max loss near $99. A few gap days drive the mean.
- Trades overlap. Debit-spread t-stats divide n by 5. Calm and trend regimes cluster in time (circular-shift p
  given).
- Survivorship: SPY only, and SPY survived. Rates are flat at 4%. Pre-2012 widths are probably understated.
- The HMM was frozen at its design fit (no 30-day refits, unlike the source). The spec's model-selection rule
  was our reading.
