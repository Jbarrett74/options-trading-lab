"""Fit and freeze the regime gates on DESIGN data only (2005-01-01 .. 2017-12-31). Run once.

Writes gates_frozen.json (thresholds, HMM parameters, state labels, model-selection table). Uses no option P&L:
thresholds are terciles of each gate input over design sessions; the HMMs are fitted on design feature rows.

HMM model selection (our reading of the spec, which does not say how BIC and out-of-sample LL are combined):
for k = 2..5, BIC from a fit on the whole design window, and out-of-sample log-likelihood (OOS LL) on the last
20% of the window from a fit on the first 80%. Choose the smallest k whose BIC is within 1% of the best BIC and
whose OOS LL is within 1% of the best OOS LL; if no k meets both, take the k with the best OOS LL.
8 restarts with seeds 7..14. States are labelled by the mean of the volatility feature, calmest first.
"""
import json
import os
import sys
from datetime import date

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gates as G  # noqa: E402
import hmm as H  # noqa: E402

D0, D1 = date(2005, 1, 1), date(2017, 12, 31)
SEEDS = list(range(7, 15))


def select_and_fit(X, names, ks):
    n = len(X)
    cut = int(n * 0.8)
    rows = []
    for k in ks:
        full = H.fit(X, k, SEEDS)
        tr = H.fit(X[:cut], k, SEEDS)
        oos = H.loglik(X[cut:], tr)
        bic = -2 * full["ll"] + H.n_params(k, X.shape[1]) * np.log(n)
        rows.append(dict(k=k, ll=full["ll"], bic=float(bic), oos_ll=float(oos), model=full))
        print(f"  k={k} ll={full['ll']:.1f} bic={bic:.1f} oos_ll={oos:.1f}")
    best_bic = min(r["bic"] for r in rows)
    best_oos = max(r["oos_ll"] for r in rows)
    pick = None
    for r in rows:
        if abs(r["bic"] - best_bic) <= 0.01 * abs(best_bic) and abs(r["oos_ll"] - best_oos) <= 0.01 * abs(best_oos):
            pick = r
            break
    if pick is None:
        pick = max(rows, key=lambda r: r["oos_ll"])
    m = pick["model"]
    vol_col = names.index("logvol20")
    order = np.argsort(m["means"][:, vol_col])
    m = dict(pi=m["pi"][order], A=m["A"][np.ix_(order, order)], means=m["means"][order], covs=m["covs"][order],
             ll=m["ll"], iters=m["iters"])
    k = pick["k"]
    sel = [dict(k=r["k"], ll=r["ll"], bic=r["bic"], oos_ll=r["oos_ll"]) for r in rows]
    return dict(k=k, labels=G.LADDERS[k], features=names, model=H.to_json(m), selection=sel,
                rule="smallest k within 1% of best BIC and best OOS LL, else best OOS LL")


def main():
    d = G.spy_daily()
    z = G.hmm_features(d)
    zd = z[(z.index >= D0) & (z.index <= D1)]
    print("design feature rows", len(zd), zd.index[0], zd.index[-1])
    print("5-feature HMM")
    h5 = select_and_fit(zd.values, list(zd.columns), [2, 3, 4, 5])
    print("volatility-only HMM (2 states, per spec variant 2)")
    hv = select_and_fit(zd[["logvol20"]].values, ["logvol20"], [2])
    # thresholds: terciles of the gate inputs over design sessions, each read from the previous session's row
    t = G.input_table(frozen={"thresholds": {}, "hmm5": None})
    sess = [x for x in G.E.trading_days(D0, D1)]
    idx = np.array(list(t.index))
    prev_rows = t.iloc[[np.searchsorted(idx, s) - 1 for s in sess]]
    th = {
        "vix_q33": float(prev_rows.vix.quantile(1 / 3)), "vix_q67": float(prev_rows.vix.quantile(2 / 3)),
        "vrp_q33": float(prev_rows.vrp.quantile(1 / 3)), "vrp_q67": float(prev_rows.vrp.quantile(2 / 3)),
        "absret_q33": float(prev_rows.ret.abs().quantile(1 / 3)),
        "absret_q67": float(prev_rows.ret.abs().quantile(2 / 3)),
    }
    out = dict(created="2026-12-13", design_window=[str(D0), str(D1)], n_design_sessions=len(sess),
               thresholds=th, hmm5=h5, hmmvol=hv, switching=dict(takeover=G.TAKEOVER, confirm=G.CONFIRM,
                                                                 cooldown=G.COOLDOWN, uncertain_gap=G.UNCERTAIN_GAP),
               note="Frozen. Fitted on design data only. Do not refit.")
    with open(G.FROZEN_PATH, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(th, indent=1))
    print("hmm5 k =", h5["k"], h5["labels"])


if __name__ == "__main__":
    main()
