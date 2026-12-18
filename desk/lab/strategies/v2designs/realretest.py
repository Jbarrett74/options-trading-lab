"""Real-price retest of the cost model (desk/specs/realprice_retest_2026-12-18.md)."""
import os, math
from datetime import date
import numpy as np, pandas as pd
from common import E, OUT, tstat

R = os.path.join(os.path.dirname(__file__), "../../realopt/retest/")
plan = pd.read_csv(R + "plan_trades.csv")
bars = pd.read_csv(R + "bars.csv")
bars = bars[(bars.interpolated.astype(str) == "0") & bars.close.notna() & (bars.begins_at.astype(str).str[:10] == bars.entry.astype(str))]
px = {(r.expiry, r.type, int(r.strike)): float(r.close) for r in bars.itertuples()}
spy = E._daily("SPY")
rows, dropped = [], 0
for t in plan.itertuples():
    d, e, K = date.fromisoformat(t.entry), date.fromisoformat(t.expiry), int(t.K)
    S0, ST, v = float(spy.loc[d, "close"]), float(spy.loc[e, "close"]), E.vix(d)
    for name, legs, keys in (("R1 bull call", [(+1, K, "C"), (-1, K + 1, "C")], [("call", K), ("call", K + 1)]),
                             ("R2 bear put", [(+1, K, "P"), (-1, K - 1, "P")], [("put", K), ("put", K - 1)])):
        if any((t.expiry, ty, k) not in px for ty, k in keys): dropped += 1; continue
        real = [px[(t.expiry, ty, k)] for ty, k in keys]
        p = E.price_spread("SPY", S0, legs, (d, "16:00"), e, vix=v, cost_mult=1.0)
        halves = [l["half"] for l in p["legs"]]
        settle = E.settle_value(legs, ST)
        real_mid = real[0] - real[1]
        real_cons = real_mid + halves[0] + halves[1]
        rows.append(dict(trade=name, expiry=t.expiry, real_mid_debit=real_mid, eng_mid_debit=p["mid"], eng_cons_debit=p["entry"],
                         pnl_real_mid=(settle - real_mid) * 100 - 0.08, pnl_real_cons=(settle - real_cons) * 100 - 0.08,
                         pnl_eng_cons=(settle - p["entry"]) * 100 - 0.08,
                         gap_long=p["legs"][0]["mid"] - real[0], gap_short=p["legs"][1]["mid"] - real[1]))
df = pd.DataFrame(rows); df.to_csv(os.path.join(OUT, "realretest_trades.csv"), index=False)
lines = [f"trades priced {len(df)}, dropped (missing/interpolated leg) {dropped}"]
for name, g in df.groupby("trade"):
    lines.append(f"{name}: n {len(g)} | debit real {g.real_mid_debit.mean():.3f} vs engine mid {g.eng_mid_debit.mean():.3f} (engine minus real {(g.eng_mid_debit-g.real_mid_debit).mean():+.3f}, t {tstat((g.eng_mid_debit-g.real_mid_debit).values):.2f})")
    for c in ("pnl_real_mid", "pnl_real_cons", "pnl_eng_cons"):
        lines.append(f"   {c}: mean {g[c].mean():.2f} t {tstat(g[c].values):.2f} win {(g[c]>0).mean():.3f}")
    lines.append(f"   leg mid gap engine minus real: long {g.gap_long.mean():+.3f}, short {g.gap_short.mean():+.3f}")
txt = "\n".join(lines); print(txt)
open(os.path.join(OUT, "realretest.txt"), "w").write(txt + "\n")
