"""PREREG amendment gates for F1/F2: (8) excess over random direction with t; (9) real-price reprice summary."""
import math
import numpy as np
import pandas as pd
from common import OUT

out = []


def tt(x):
    x = np.asarray(x, float)
    return x.mean(), x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))


names = {"F1": "H1_IWM_bullcall_W2_retle-1.5_tp2", "F2": "H1_IWM_bullcall_W2_retle-1.0_tp2"}
for f, n in names.items():
    des = pd.read_csv(f"{OUT}/trades_design_{n}.csv")
    des = des[des.entry != "2005-06-10"]  # false signal from the unadjusted 2005 IWM split
    val = pd.read_csv(f"{OUT}/trades_validation_{f}.csv")
    hol = pd.read_csv(f"{OUT}/trades_holdout_{f}.csv")
    for lab, t in (("design", des), ("validation", val), ("holdout", hol), ("design+validation", pd.concat([des, val])),
                   ("all", pd.concat([des, val, hol]))):
        ex = 0.5 * (t.pnl - t.pnl_mirror)  # trade minus coin-flip expectation
        m, ts = tt(ex)
        pm, pt = tt(t.pnl)
        out.append(dict(finalist=f, period=lab, n=len(t), mean_pnl=pm, t_pnl=pt, random_dir_mean=(0.5 * (t.pnl + t.pnl_mirror)).mean(),
                        excess_mean=m, excess_t=ts))
g = pd.DataFrame(out)
g.to_csv(f"{OUT}/gate8_excess_over_random.csv", index=False, float_format="%.3f")
print(g.round(2).to_string(index=False))

# real reprice extra views
d = pd.read_csv(f"{OUT}/real_reprice_trades.csv")
d = d[d.status == "ok"]
FEE = 0.04
# fitted cost x1.5 (approximate: add 0.5 x the fitted half-width on both legs at entry, and on exit if tp)
def fit_hw(p):
    return 0.0053 + 0.0097 * p
extra = 0.5 * (d.real_debit_fit - d.real_mid_debit)  # half again the entry cost
d["real_pnl_fit_x15"] = d.real_pnl_fit - extra * 100 * np.where(d.real_exit_fit.str.startswith("tp"), 2, 1) - 0.5 * 2 * FEE * 2
cap = d[d.real_debit_fit * 100 + 0.16 <= 60]
rows = []
for lab, s in (("all 32", d), ("cap-compliant (real max loss <= $60)", cap)):
    for f in ("all", "F1", "F2"):
        q = s if f == "all" else s[s.fins.str.contains(f)]
        r = dict(subset=lab, finalist=f, n=len(q))
        for c in ("engine_pnl", "real_pnl_fit", "real_pnl_fit_x15", "real_pnl_harsh"):
            m, ts = tt(q[c])
            r[c + "_mean"], r[c + "_t"] = m, ts
        r["mid_gap_real_minus_engine"] = (q.real_mid_debit - q.engine_mid_debit).mean()
        rows.append(r)
s = pd.DataFrame(rows)
s.to_csv(f"{OUT}/gate9_real_reprice_summary.csv", index=False, float_format="%.3f")
print(s.round(2).to_string(index=False))
print("expiry moved later than engine's:", (d.real_expiry != d.model_expiry).sum(), "of", len(d))
