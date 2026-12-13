"""PREREG checks, bootstrap bankroll and clustering for finalists F1, F2 (and F4 for information)."""
import math
import numpy as np
import pandas as pd
from common import OUT

rng = np.random.default_rng(20261213)
rows = []
for f in ("F1", "F2", "F4"):
    name = {"F1": "H1|IWM|bullcall|W2|ret<=-1.5|tp2", "F2": "H1|IWM|bullcall|W2|ret<=-1.0|tp2",
            "F4": "H5|IWM|bullput|W2|ret<=-1.5|hold"}[f]
    des = pd.read_csv(f"{OUT}/trades_design_{name.replace('|', '_').replace('<=', 'le')}.csv")
    val = pd.read_csv(f"{OUT}/trades_validation_{f}.csv")
    hol = pd.read_csv(f"{OUT}/trades_holdout_{f}.csv")
    dv = pd.concat([des, val])
    x = dv.pnl.values
    t_dv = x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))
    allt = pd.concat([des, val, hol])
    oos = pd.concat([val, hol])

    def maxdd(p):
        eq = 1000 + np.cumsum(p)
        peak = np.maximum.accumulate(np.r_[1000, eq])[1:]
        return (peak - eq).max()
    # bootstrap OOS trades
    po = oos.pnl.values
    ruined, ends, dds = 0, [], []
    for _ in range(1000):
        eq, peak, dd, dead = 1000.0, 1000.0, 0.0, False
        for p in rng.choice(po, size=len(po), replace=True):
            if eq < 60:
                dead = True
                break
            eq += p
            peak = max(peak, eq)
            dd = max(dd, peak - eq)
        ruined += dead or eq < 60
        ends.append(eq)
        dds.append(dd)
    yr = allt.assign(y=pd.to_datetime(allt.entry).dt.year).groupby("y").pnl.agg(["count", "sum"])
    top3 = yr["sum"].sort_values(ascending=False).head(3)
    rows.append(dict(finalist=f, variant=name, n_design_val=len(dv), mean_design_val=x.mean(), t_design_val=t_dv,
                     n_oos=len(oos), mean_oos=po.mean(), median_oos=np.median(po), win_oos=(po > 0).mean(),
                     excess_over_random_oos=(oos.pnl - 0.5 * (oos.pnl + oos.pnl_mirror)).mean(),
                     maxdd_full_seq=maxdd(allt.pnl.values), maxdd_oos_seq=maxdd(po),
                     boot_ruin_pct=ruined / 10, boot_median_end=np.median(ends), boot_p05_end=np.percentile(ends, 5),
                     boot_median_maxdd=np.median(dds), boot_p95_maxdd=np.percentile(dds, 95),
                     total_pnl_all=allt.pnl.sum(), top3_years=";".join(f"{k}:{v:.0f}" for k, v in top3.items()),
                     losing_years=int((yr["sum"] < 0).sum()), years=len(yr)))
    print(f, yr.T.round(0).to_string())
df = pd.DataFrame(rows)
df.to_csv(f"{OUT}/finalist_stats.csv", index=False, float_format="%.3f")
pd.set_option("display.width", 250)
print(df.round(2).T.to_string())
