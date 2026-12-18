# Real-price retest of the cost model (pre-registered 2026-12-18)

Question: is the engine too harsh? Compare engine prices with real Robinhood daily closes on the same trades.

Trades: every SPY monthly expiry 2018-01 to 2026-11 (third Friday, Thursday if Friday is a holiday). Entry at the 16:00 close 5 sessions before expiry. K = round(SPY close at entry).
- R1 bull call: buy K call, sell K+1 call. R2 bear put: buy K put, sell K-1 put. Held to expiry, settled at intrinsic on the SPY expiry close.
Pricing, per trade, three ways:
- real_mid: entry = real close of each leg (net debit). Not executable; a mid-like price.
- real_cons: real close plus the engine's modeled half bid/ask width on each leg (pay up on the long, give up on the short), plus $0.08 fees.
- engine_cons: engine adopted mode, unscaled, at the same date, strikes and VIX (the method all earlier tests used).
Report mean P&L, t, n for each, and the mean gap engine minus real per leg. Contracts whose close bar is interpolated or missing are dropped and counted.
This is a calibration check, not a strategy test: no gate pass is possible from it. If real_cons is clearly better than engine_cons (gap > $5 per trade, t >= 2), earlier failures near the line get re-run with a corrected cost; otherwise the earlier conclusions stand.
