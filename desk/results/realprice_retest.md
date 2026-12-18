# Real-price retest of the cost model (2026-12-18)

Spec: desk/specs/realprice_retest_2026-12-18.md (pre-registered, commit 8642f27).
Data: Robinhood daily closes for expired SPY options, 428 contracts, 107 monthly expiries 2018-01 to 2026-11.
Entry at the close 5 sessions before expiry, K = round(close), 1-wide spreads, settle at intrinsic, $0.08 fees.
Dropped: 0 (no missing or interpolated entry bars).
Script: desk/lab/strategies/v2designs/realretest.py, output out/realretest.txt and out/realretest_trades.csv.

## Results (per 1-lot)

R1 bull call (buy K call, sell K+1 call), n 107
- real debit 0.545 vs engine mid 0.573 (engine too rich by 0.028, t 8.25)
- real_mid -9.07 (t -1.91), real_cons -14.57 (t -3.06), engine_cons -18.48 (t -3.88), win 44.9%
- real_cons minus engine_cons +3.91 per trade (paired t 11.52)

R2 bear put (buy K put, sell K-1 put), n 107
- real debit 0.422 vs engine mid 0.376 (engine too cheap by 0.046, t -8.49)
- real_mid +9.02 (t 1.89), real_cons +3.61 (t 0.76), engine_cons +7.25 (t 1.52), win 51.4%
- real_cons minus engine_cons -3.64 per trade (paired t -6.72)

Both combined: real_cons minus engine_cons +0.14 per trade (t 0.33).

## Verdict under the pre-registered rule

The rule was: re-run near-line failures only if real_cons beats engine_cons by more than $5 per trade with t >= 2.
Neither spread type clears $5. The engine is not too harsh overall. Earlier conclusions stand.

## What the retest did find

The engine has a skew error on SPY near-the-money 1-wide spreads 5 sessions out.
- It prices call spreads about 3 cents too high, which made bullish call-spread backtests about $4 per trade too pessimistic.
- It prices put spreads about 5 cents too low, which made bearish put-spread backtests about $3.6 per trade too optimistic.
- Leg level: engine mids run about 13-16 cents above real call closes and 10-14 cents below real put closes.

Whether a $4 correction would move any earlier bullish call-spread failure past gate 3 has not been checked one by one. The pre-registered rule does not call for it.

## Limits

- Real closes are not mids. Robinhood gives no historical bid/ask, so real_cons still uses the model half-width.
- Bars before about mid-2020 look like single marks (open = close, implausible high/low). Only the close was used.
- One entry rule, one moneyness, one horizon. The skew error may differ at other strikes or horizons.
- R2 at real_mid (+9.02, t 1.89) is not an edge. It has no costs, t is under 2, and it was not a pre-registered strategy.
