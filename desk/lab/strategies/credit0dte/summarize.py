"""Summarise trades_<period>.pkl -> summary_<period>.csv (and print). Random baseline: per eligible day pick put
or call (mirror rule) by coin flip, 1,000 draws; reports mean of the draw means and the 5-95% range."""
import os, sys
import numpy as np
import pandas as pd
from common import HERE


def stats(p):
    n = len(p)
    if n == 0:
        return dict(n=0)
    sd = p.std(ddof=1) if n > 1 else np.nan
    return dict(n=n, win_rate=round((p > 0).mean(), 3), mean_pnl=round(p.mean(), 2), median_pnl=round(p.median(), 2),
                sd=round(sd, 2), t_stat=round(p.mean() / (sd / np.sqrt(n)), 2) if n > 1 and sd > 0 else np.nan,
                worst=round(p.min(), 2), best=round(p.max(), 2))


def random_baseline(g, draws=1000, seed=7):
    """g: base-run rows (put and call) for one variant. Days where neither side trades are dropped."""
    piv = g.pivot_table(index="date", columns="cp", values="pnl", aggfunc="first")
    for c in ("P", "C"):
        if c not in piv:
            piv[c] = np.nan
    P, C = piv["P"].values, piv["C"].values
    rng = np.random.default_rng(seed)
    means = []
    for _ in range(draws):
        pick = np.where(rng.random(len(P)) < 0.5, P, C)
        pick = pick[~np.isnan(pick)]
        if len(pick):
            means.append(pick.mean())
    if not means:
        return dict(rand_mean=np.nan, rand_p05=np.nan, rand_p95=np.nan, call_mirror_mean=np.nan)
    m = np.array(means)
    return dict(rand_mean=round(m.mean(), 2), rand_p05=round(np.percentile(m, 5), 2),
                rand_p95=round(np.percentile(m, 95), 2), call_mirror_mean=round(np.nanmean(C), 2) if np.isfinite(C).any() else np.nan)


def main():
    period = sys.argv[1]
    t = pd.read_pickle(os.path.join(HERE, f"trades_{period}.pkl"))
    out = []
    for (v, run), g in t.groupby(["variant", "run"]):
        puts = g[(g.cp == "P")]
        tr = puts[puts.traded]
        row = dict(variant=v, period=period, run=run, eligible_days=len(puts), **stats(tr.pnl))
        if len(tr):
            row.update(mean_credit=round(tr.credit.mean(), 3), max_loss_max=round(tr.max_loss.max(), 2),
                       stop_rate=round((tr.reason == "sl").mean(), 3), tp_rate=round((tr.reason == "tp").mean(), 3))
        if run == "base" and len(tr):
            row.update(random_baseline(g[g.traded]))
        out.append(row)
    s = pd.DataFrame(out)
    s.to_csv(os.path.join(HERE, f"summary_{period}.csv"), index=False)
    pd.set_option("display.width", 250)
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
