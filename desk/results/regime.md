# Family: regime (gates)

Spec: desk/specs/AaronMontano99__whynot-lite.md. Scripts: desk/lab/strategies/regime/. Written 2026-12-13.
Read-only research. No orders were placed, cancelled or changed.

## Question
Do simple regime gates, decided before 10:00 ET from data up to the previous close, separate good days from
bad days for three plain SPY base trades? And can any gated trade pass PREREG.md?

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
  vol) 2.48 / 5.06; |prior-day return| 0.28% / 0.77%.
- HMM: own numpy Gaussian HMM, full covariance, the spec's 5 features, expanding z-scores, 60-row burn-in,
  8 restarts (seeds 7-14). Fitted once on 2005-2017 feature rows (3,271), then frozen (no 30-day refits, unlike
  the source). k chosen from 2-5: k = 5 had both the best BIC (26,282) and the best out-of-sample LL on the last
  20% (-2,240), so CALM_UP, CALM, CHOP, STRESS, CRASH. Labels by mean volatility feature. Forward-filtered only.
  Spec switching rules (takeover 0.70, confirm 3, cooldown 3, uncertain gap 0.15). A volatility-only 2-state
  HMM is spec variant 2.
- Gate for day d reads only the previous session's row; checked by truncating the data at d (same answer).
- t-stats use n / overlap. 23 gates x 3 trades = 69 tests (66 with at least 30 trades on each side), so the
  bar is t >= 3.

## Design 2005-2017: ungated base trades (design_base.csv)
| Trade | n | mean $ | median $ | win | t | mean x1.5 | max loss median / max | share max loss <= $60 |
|---|---|---|---|---|---|---|---|---|
| put_debit | 3,229 | -6.50 | -14.16 | 33% | -5.8 | -9.27 | 38 / 51 | 100% |
| call_debit | 3,229 | -9.67 | -4.16 | 44% | -7.9 | -12.87 | 59 / 69 | 52% |
| put_credit0 | 551 | +8.17 | +15.92 | 75% | +7.5 | +7.61 | 74 / 95 | 11% |

## Design: gates (all 69 rows in desk/lab/strategies/regime/design_gates.csv)
- Debit spreads: no gate makes either one positive. The best separations were hmm5_switch_ok on call_debit
  (-8.29 inside vs -14.19 outside, t_diff 2.2) and hmmvol_switch_ok on put_debit (-4.67 vs -8.24, t_diff 1.6).
  Neither clears t >= 3. Calm regimes lose less on both debit spreads; nothing turns them positive.
- put_credit0: above_sma20 is the only gate with t_diff >= 3: +11.51 inside (n 372) vs +1.25 outside (n 179),
  t_diff 3.87, circular-shift p < 0.001. Inside the gate the coin-flip baseline is also +9.72, so most of the
  inside mean is the model's short-premium return, not direction.
- The HMM gates point the wrong way for 0DTE credit: hmm5_switch_ok inside +6.81 vs outside +15.00.

## Finalists (written before validation was run)
Rule fixed in study.py before the design run: pairs with mean_in > 0 at x1.0 and x1.5 and mean_in > mean_out,
ranked by t_diff, at most 4. Only the first clears the t >= 3 bar; the other three get their one validation look
as information only and cannot pass PREREG.

| # | Trade | Gate | design n_in | mean in | mean in x1.5 | mean out | t_in | t_diff | clears bar |
|---|---|---|---|---|---|---|---|---|---|
| F1 | put_credit0 | above_sma20 | 372 | +11.51 | +10.96 | +1.25 | 10.7 | 3.87 | yes |
| F2 | put_credit0 | above_sma50 | 404 | +9.67 | +9.13 | +4.07 | 8.7 | 1.93 | no |
| F3 | put_credit0 | trend_all_up | 322 | +9.90 | +9.38 | +5.75 | 8.5 | 1.77 | no |
| F4 | put_credit0 | vrp_low | 175 | +10.06 | +9.53 | +7.30 | 5.4 | 1.21 | no |

Validation pass rule (fixed): mean inside > 0 at x1.0 and x1.5, and inside > outside, in 2018-2022.
Known before validation: only 30 of F1's 372 design trades had max loss <= $60 (PREREG bar 1). An ATM 1-wide
0DTE put credit spread needs a credit of at least $0.41 to fit, which mostly happens when VIX is high.
