# Research batch 2026-12-18 (L1-L5), design period 2010-06 to 2017

Spec: desk/specs/batch_2026-12-18.md (commit 99b49db). Script: desk/lab/strategies/v2designs/batch1218.py. All five fail at the design stage, so none went on to validation.

- L1 VIX crush -> bull call H5: n 25, +6.56 (t 0.67), x1.5 +2.56, vs base +14.01 (t 1.42). Fail: n under 30, t far under 3.
- L2 rich premium (VIX minus rv10 >= 8) -> bull put H7: n 132, -25.94 (t -6.45). Fail, worse than selling every day (-18.31).
- L3 complacency (low VIX) -> bear put H20: n 389, -11.27 (t -4.72). Fail. It beats buying puts every day (+8.67, t 3.31) but still loses money.
- L4 20-day low in uptrend -> bull call H10: n 96, -4.19 (t -0.82). Fail.
- L5 year-end -> bull call H5: n 35, -0.39 (t -0.05). Fail.

The real-price retest earlier today found the engine prices SPY call spreads about $4 per trade too high. L1 and L5 are call spreads, and neither clears the t bar even with $4 added back: L1 would be about +10.5 on 25 trades and L5 about +3.6. [Likely] Neither would pass.
