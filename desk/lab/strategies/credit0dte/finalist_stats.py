"""Finalist checks: gate 8 (put trade vs the same rule in a random direction, paired by day, t-stat of the
difference), bankroll bootstrap on out-of-sample (validation) trades, chronological worst drawdown on
design + validation. Writes finalist_stats.csv."""
import os
import numpy as np
import pandas as pd
from common import HERE

FIN = ["A5", "A5s", "C4", "C4s"]


def paired_vs_random(t, v):
    g = t[(t.variant == v) & (t.run == "base") & t.traded]
    piv = g.pivot_table(index="date", columns="cp", values="pnl", aggfunc="first").dropna()
    d = 0.5 * (piv["P"] - piv["C"])        # put minus the coin-flip expectation 0.5*(P+C)
    return len(d), d.mean(), d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))


def bankroll(p, start=1000.0, paths=1000, seed=11, stop_below=59.16):
    rng = np.random.default_rng(seed)
    ruined, ends, dds = 0, [], []
    for _ in range(paths):
        eq, peak, mdd, dead = start, start, 0.0, False
        for x in rng.choice(p, size=len(p), replace=True):
            if eq < stop_below:
                dead = True
                break
            eq += x
            peak = max(peak, eq); mdd = max(mdd, peak - eq)
        ruined += dead or eq < stop_below
        ends.append(eq); dds.append(mdd)
    return 100 * ruined / paths, np.median(ends), np.median(dds), np.percentile(dds, 95)


def main():
    td = pd.read_pickle(os.path.join(HERE, "trades_design.pkl"))
    tv = pd.read_pickle(os.path.join(HERE, "trades_validation.pkl"))
    rows = []
    for v in FIN:
        nd, md, tdz = paired_vs_random(td, v)
        nv, mv, tvz = paired_vs_random(tv, v)
        pv = tv[(tv.variant == v) & (tv.run == "base") & (tv.cp == "P") & tv.traded].sort_values("date").pnl.values
        pd_ = td[(td.variant == v) & (td.run == "base") & (td.cp == "P") & td.traded].sort_values("date").pnl.values
        ruin, med_end, med_dd, p95_dd = bankroll(pv)
        eq = 1000 + np.cumsum(np.r_[pd_, pv])
        chrono_dd = float(np.max(np.maximum.accumulate(np.r_[1000, eq]) - np.r_[1000, eq]))
        rows.append(dict(variant=v, design_vs_random_n=nd, design_vs_random_mean=round(md, 2),
                         design_vs_random_t=round(tdz, 2), valid_vs_random_n=nv, valid_vs_random_mean=round(mv, 2),
                         valid_vs_random_t=round(tvz, 2), boot_oos_trades=len(pv), boot_ruin_pct=ruin,
                         boot_median_end=round(med_end, 0), boot_median_maxdd=round(med_dd, 0),
                         boot_p95_maxdd=round(p95_dd, 0), chrono_maxdd_design_valid=round(chrono_dd, 0),
                         chrono_end_equity=round(float(eq[-1]), 0)))
    s = pd.DataFrame(rows)
    s.to_csv(os.path.join(HERE, "finalist_stats.csv"), index=False)
    pd.set_option("display.width", 250)
    print(s.to_string(index=False))


if __name__ == "__main__":
    main()
