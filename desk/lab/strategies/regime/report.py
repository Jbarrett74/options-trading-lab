"""After validation and holdout: PREREG checks, bankroll bootstrap and the registry for the regime family.

Bankroll: start $1,000, one spread per trade. Out-of-sample trades = finalist's gated trades in validation
(run 2 opened no holdout: no finalist cleared the design bar, so holdout trades are never computed here).
1,000 bootstrap paths draw that many trades with replacement;
a path is "ruined" when equity falls below the next trade's max loss (it can no longer trade). Also reports the
actual-order worst drawdown (PREREG bar 6: under $400). "cap60" = only trades whose max loss incl. fees <= $60.
Writes prereg_checks.csv and desk/results/regime_registry.csv. Read-only research.
"""
import json
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gates as G  # noqa: E402
import study as S  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
rng = np.random.default_rng(7)


def gated(trade, gate, cm, cap=False):
    b = pd.read_csv(os.path.join(HERE, "base_trades.csv"))
    b["date"] = [date.fromisoformat(x) for x in b.date]
    x = b[(b.trade == trade) & (b.cost_mult == cm)].sort_values("date").set_index("date")
    gt = G.gate_table(list(x.index))
    x = x[gt[gate] == True]  # noqa: E712
    if cap:
        x = x[x.max_loss <= 60]
    return x


def per(x, name):
    a, z = S.PERIODS[name]
    return x[(x.index >= a) & (x.index <= z)]


def maxdd(p, start=1000.0):
    eq = start + np.cumsum(p)
    peak = np.maximum.accumulate(np.r_[start, eq])[1:]
    return float((peak - eq).max())


def bootstrap(pnl, ml, n_paths=1000, start=1000.0):
    n = len(pnl)
    ruined, ends, dds = 0, [], []
    for _ in range(n_paths):
        k = rng.integers(0, n, n)
        eq, peak, dd, dead = start, start, 0.0, False
        for i in k:
            if eq < ml[i]:
                dead = True
                break
            eq += pnl[i]
            peak = max(peak, eq)
            dd = max(dd, peak - eq)
        ruined += dead
        ends.append(eq)
        dds.append(dd)
    return ruined / n_paths, float(np.median(ends)), float(np.median(dds)), float(np.percentile(dds, 95))


def main():
    fin = json.load(open(os.path.join(HERE, "finalists.json")))["finalists"]
    rows = []
    for f in fin:
        for cap in (False, True):
            x1 = gated(f["trade"], f["gate"], 1.0, cap)
            x15 = gated(f["trade"], f["gate"], 1.5, cap)
            dv = pd.concat([per(x1, "design"), per(x1, "validation")])
            oos = per(x1, "validation")
            r = dict(trade=f["trade"], gate=f["gate"], subset="cap60" if cap else "all")
            for p in ("design", "validation"):
                y, y15 = per(x1, p), per(x15, p)
                r[f"n_{p}"] = len(y)
                r[f"mean_{p}"] = y.pnl.mean()
                r[f"median_{p}"] = y.pnl.median()
                r[f"win_{p}"] = (y.pnl > 0).mean()
                r[f"mean_x1.5_{p}"] = y15.pnl.mean()
                r[f"maxloss_max_{p}"] = y.max_loss.max()
            r["t_design_plus_val"] = S.tstat(dv.pnl.values, 1)
            r["n_design_plus_val"] = len(dv)
            r["share_trades_maxloss_le60"] = (x1.max_loss <= 60).mean()
            r["oos_n"] = len(oos)
            r["oos_maxdd_actual"] = maxdd(oos.pnl.values)
            r["design_val_maxdd_actual"] = maxdd(dv.pnl.values)
            ru, med, ddm, dd95 = bootstrap(oos.pnl.values, oos.max_loss.values)
            r.update(boot_ruin_pct=100 * ru, boot_median_end=med, boot_median_maxdd=ddm, boot_p95_maxdd=dd95)
            r["prereg_bar1_maxloss60"] = bool(x1.max_loss.max() <= 60)
            r["prereg_bar2_n100"] = len(dv) >= 100
            r["prereg_bar3_all_positive"] = "not reached (holdout not opened)"
            r["prereg_bar4_t3"] = bool(r["t_design_plus_val"] >= 3)
            r["prereg_bar5_x1.5_design_val"] = all(r[f"mean_x1.5_{p}"] > 0 for p in ("design", "validation"))
            r["prereg_bar6_dd400_design_val"] = r["design_val_maxdd_actual"] < 400
            r["share_trades_maxloss_le60"] = (dv.max_loss <= 60).mean()
            rows.append(r)
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(HERE, "prereg_checks.csv"), index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    print(d.round(2).T.to_string())

    # registry: every gate x trade in design, plus finalists in validation / holdout
    reg = []
    dg = pd.read_csv(os.path.join(HERE, "design_gates.csv"))
    fins = {(f["trade"], f["gate"]): i + 1 for i, f in enumerate(fin)}
    for _, r in dg.iterrows():
        tag = f"F{fins[(r.trade, r.gate)]}" if (r.trade, r.gate) in fins else ""
        reg.append(dict(family="regime", variant=f"{r.trade} | gate {r.gate} ON", source="AaronMontano99/whynot-lite + task gates",
                        period="design 2005-2017", n=r.n_in, win_rate=r.win_in, mean_pnl=r.mean_in, t_stat=r.t_in,
                        **{"cost_x1.5_mean": r["mean_in_x1.5"]}, max_loss=r.max_loss_in,
                        verdict=("finalist " + tag) if tag else "not chosen", date="2026-12-13",
                        notes=f"outside mean {r.mean_out:.2f}; t_diff {r.t_diff:.2f}; p_shift {r.p_shift:.3f}; "
                              f"t_vs_rand_dir {r.t_vs_rand_dir:.2f}; t_vs_rand_days {r.t_vs_rand_days:.2f}; coin-flip direction inside {r.rand_dir_in:.2f}; overlap {r.overlap}; engine model prices (fixed timezone)"))
    for p in ("validation",):
        v = pd.read_csv(os.path.join(HERE, f"{p}.csv"))
        for _, r in v.iterrows():
            pk = d[(d.trade == r.trade) & (d.gate == r.gate) & (d.subset == "all")].iloc[0]
            verdict = "FAIL PREREG: design t < 3, max loss > $60 on most trades, t vs random direction < 2"
            reg.append(dict(family="regime", variant=f"{r.trade} | gate {r.gate} ON", source="AaronMontano99/whynot-lite + task gates",
                            period="validation 2018-2022", n=r.n_in,
                            win_rate=r.win_in, mean_pnl=r.mean_in, t_stat=r.t_in,
                            **{"cost_x1.5_mean": r["mean_in_x1.5"]}, max_loss=r.max_loss_in,
                            verdict=f"{'pass' if r[f'pass_{p}'] else 'fail'} {p} rule; {verdict}", date="2026-12-13",
                            notes=f"outside mean {r.mean_out:.2f}; t_diff {r.t_diff:.2f}; t_vs_rand_dir {r.t_vs_rand_dir:.2f}; coin-flip direction inside "
                                  f"{r.rand_dir_in:.2f}; cap60 subset n {int(r.n_in_cap60)} mean {r.mean_in_cap60:.2f}"))
    out = pd.DataFrame(reg)[["family", "variant", "source", "period", "n", "win_rate", "mean_pnl", "t_stat",
                             "cost_x1.5_mean", "max_loss", "verdict", "date", "notes"]]
    out.to_csv(os.path.join(REPO, "desk", "results", "regime_registry.csv"), index=False, float_format="%.4f")
    print("registry rows", len(out))


if __name__ == "__main__":
    main()
