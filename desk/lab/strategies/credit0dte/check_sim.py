"""Check sim.Day.run against engine.simulate_vertical (engine with the ET timestamp fix of commit 203539e) on
2026 Robinhood 5-minute days and on 1-minute days sampled 2005-2026."""
from datetime import date
import numpy as np
from common import E, daily_features
from sim import Day

f = daily_features()
days = ([d for d in f.index if date(2026, 4, 13) <= d <= date(2026, 12, 11)][::9]
        + [d for d in f.index if date(2005, 1, 3) <= d <= date(2026, 4, 8)][::97])
diffs = []
for d in days:
    day = Day(d, f.loc[d, "vix_prev"], f.loc[d, "prev_close"])
    S0 = day.spot(585)
    K = float(np.floor(S0))
    for kw in [dict(stop_mult=1.5), dict(stop_mult=None), dict(stop_mult=2.0, tp_frac=0.5)]:
        r = day.run(K, K - 1, "P", 585, 900, **kw)
        sl = None if kw.get("stop_mult") is None else (kw["stop_mult"] - 1) * -r["credit"] * -1
        tp = None if kw.get("tp_frac") is None else kw["tp_frac"] * r["credit"]
        e = E.simulate_vertical("SPY", d, d, K - 1, K, "P", entry_time="09:45", exit_date=d, exit_time="15:00",
                                sl=sl, tp=tp)
        diffs.append(abs(e["pnl"] - r["pnl"]))
        if abs(e["pnl"] - r["pnl"]) > 0.01 or abs(-e["entry_cost"] - r["credit"]) > 1e-9:
            print("MISMATCH", d, kw, r["pnl"], e["pnl"], r["reason"], e["reason"])
print("checked", len(diffs), "trades; max |pnl diff| =", max(diffs))
