"""Sensitivity of finalist F1 (0DTE ATM put credit, gate above_sma20) to the model's IV level and skew.
Scales the engine's SPY level by 0.8 / 1.0 / 1.2 and the skew slope s1 by 0.5 / 1.0 / 1.5, one at a time, and
re-prices every F1 trade (cost x1.0). This is a robustness check on a model input, not a new variant.
Writes iv_sensitivity.csv. Read-only research."""
import copy
import os
import sys
from datetime import date

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import base_trades as B  # noqa: E402
import gates as G  # noqa: E402
import study as S  # noqa: E402

E = B.E
b = pd.read_csv(os.path.join(HERE, "base_trades.csv"))
b = b[(b.trade == "put_credit0") & (b.cost_mult == 1.0)]
b["date"] = [date.fromisoformat(x) for x in b.date]
gt = G.gate_table(list(b.date))
on = gt.loc[b.date, "above_sma20"].values == True  # noqa: E712
base = copy.deepcopy(E.params())
rows = []
for label, key, mult in [("base", None, 1.0), ("level x0.8", "level", 0.8), ("level x1.2", "level", 1.2),
                         ("skew s1 x0.5", "s1", 0.5), ("skew s1 x1.5", "s1", 1.5)]:
    p = copy.deepcopy(base)
    if key == "level":
        p["level"]["SPY"] *= mult
    elif key == "s1":
        p["s1"] *= mult
    E.set_params(p)
    pnl = [B.run_vertical(r.date, r.spot, [(-1, r.strike, "P"), (+1, r.strike - 1, "P")], r.date, r.date, 1.0)["pnl"]
           for r in b.itertuples()]
    x = pd.DataFrame({"date": b.date.values, "pnl": pnl, "on": on})
    for per, (a, z) in S.PERIODS.items():
        y = x[(x.date >= a) & (x.date <= z)]
        rows.append(dict(model=label, period=per, n_in=int(y.on.sum()), mean_in=y[y.on].pnl.mean(),
                         mean_out=y[~y.on].pnl.mean(), mean_all=y.pnl.mean()))
E.set_params(None)
d = pd.DataFrame(rows)
d.to_csv(os.path.join(HERE, "iv_sensitivity.csv"), index=False, float_format="%.3f")
print(d.round(2).to_string(index=False))
