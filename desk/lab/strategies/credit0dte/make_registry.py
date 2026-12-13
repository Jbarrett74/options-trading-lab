"""Build desk/results/credit0dte_registry.csv from summary_design.csv and summary_validation.csv."""
import os
import pandas as pd
from common import HERE, LAB

SRC = {"A": "kapilcdave/floor-insurance-bot", "B": "tishan-perera/spy-credit-spread-bot",
       "C": "harunsaglam85/spy-0dte-trader"}
NOTE = {
 "A1": "ATM, SMA20 above, 1.5x stop, 15:00; credit never >= 0.41 at real 2005-17 strikes",
 "A2": "ATM, SMA20 above, no stop; never >= 0.41", "A3": "ATM every day, 1.5x stop; never >= 0.41",
 "A4": "ATM, SMA20 crossover, 2x stop; never >= 0.41",
 "A5": "cap-fit strike (lowest with credit >= 0.41), SMA20 above, 1.5x stop, 15:00",
 "A1s": "A1 on path rescaled to SPY=700; model nat ATM credit tops out near 0.38", "A2s": "rescaled; never >= 0.41",
 "A3s": "rescaled; never >= 0.41", "A4s": "rescaled; never >= 0.41", "A5s": "A5 rescaled to SPY=700 (today's trade)",
 "B1": "1 expected move OTM, 10:15, hold 15:45, SMA20 + events (2022+ only); credit never >= 0.41",
 "B2": "B1 without credit floor; max loss $99 > $60, not eligible",
 "C1": "0.20 delta, MWF, VIX 15-22, VIX/RV20 >= 1.05 stand-in for VIX3M, 50% TP, 2x stop; never >= 0.41",
 "C2": "C1 uncapped (min credit max(0.08, 0.009 VIX)); max loss $86 > $60", "C3": "C2 without VIX/RV20 gate; > $60",
 "C4": "R3D gates with cap-fit strike", "C4s": "C4 rescaled to SPY=700"}


def rows(path, period_label):
    s = pd.read_csv(os.path.join(HERE, path))
    out = []
    for v, g in s.groupby("variant"):
        b = g[g.run == "base"].iloc[0]
        c = g[g.run == "cost1.5"]
        n = int(b.n) if pd.notna(b.n) else 0
        fits = n > 0 and b.max_loss_max <= 60
        if n == 0:
            verdict = "no trades (credit below 0.41)"
        elif not fits:
            verdict = "excluded: max loss > $60"
        elif b.mean_pnl <= 0:
            verdict = "fail"
        else:
            verdict = "positive (see md)"
        out.append(dict(family="credit0dte", variant=v, source=SRC[v[0]], period=period_label, n=n,
                        win_rate=b.get("win_rate"), mean_pnl=b.get("mean_pnl"), t_stat=b.get("t_stat"),
                        **{"cost_x1.5_mean": c.mean_pnl.iloc[0] if len(c) else None},
                        max_loss=b.get("max_loss_max"), verdict=verdict, date="2026-12-13", notes=NOTE[v]))
    return out


r = rows("summary_design.csv", "design 2005-2017") + rows("summary_validation.csv", "validation 2018-2022")
out = os.path.join(os.path.dirname(LAB), "results", "credit0dte_registry.csv")
pd.DataFrame(r).to_csv(out, index=False)
print(pd.DataFrame(r)[["variant", "period", "n", "mean_pnl", "t_stat", "cost_x1.5_mean", "max_loss", "verdict"]].to_string(index=False))
