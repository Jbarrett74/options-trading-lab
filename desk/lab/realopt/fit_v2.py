"""Engine v2, step 2: fit the v2 IV surface on real expired-option closes (expiries before 2022 only).

Usage
  python3 fit_v2.py            fit on iv_points.csv rows with expiry < 2022-01-01, print errors, write
                               ../data/model_params_v2.json (model_params.json is never touched)
  python3 fit_v2.py --check    PRE-REGISTERED ONE-TIME CHECK (lead session only): score the saved
                               model_params_v2.json on expiries >= 2022-01-01. Prints errors only. Never refits,
                               never writes a file.
  --points PATH / --params PATH / --out PATH override the default files (used by the tests).

Model (see V2_METHOD.md)
  ATM, per ticker tk, x = ln(tau/21):
    ln sigma_atm = a_tk + b_tk*ln(VIX/100) + c_tk*ln(rv20) + d*x + e*x*ln(VIX/20)
  rv20 = sample sd of the last 20 close-to-close log returns of the ticker, closes up to and including the
  sample date (known at that 16:00 close), * sqrt(252). VIX = that day's close (build_points.py).
  Fitted by least squares on ln IV of points with |z| <= 0.5, each point first divided by the smile multiplier at
  its model z (a few fixed-point passes, since z depends on sigma_atm); OLS, drop the worst 2% of |residuals|,
  OLS again. Standard errors: classical and clustered by (ticker, sample date).
  Smile: v1's form and v1's values, unless a refit on 2018-2021 OTM points (soft-L1 on the dollar error, as in
  calibrate.py) lowers the leave-one-year-out price MAE.
"""
import argparse
import json
import os
import sys
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import engine as E  # noqa: E402

CUTOFF = "2022-01-01"  # pre-registration: the fit only ever sees expiries before this date
POINTS_PATH = os.path.join(HERE, "iv_points.csv")
MIN_ATM = 12        # a ticker needs at least this many ATM points to get its own a, b, c
DROP = 0.02         # share of worst |residuals| dropped before the final OLS
SMILE_KEYS = ("s1", "s1_term", "s2_put", "s2_call")
SMILE_LB = (-0.6, -0.2, -0.05, -0.05)  # same bounds as calibrate.py
SMILE_UB = (0.4, 0.2, 0.3, 0.3)


# ----------------------------------------------------------------------------------------------- data
def load_points(path=POINTS_PATH, check=False):
    """Usable points; expiry < CUTOFF (fit) or >= CUTOFF (check). Adds rv20, x, year, atm, otm, is_call."""
    o = pd.read_csv(path)
    o = o[o.usable.astype(str).str.lower().isin(["true", "1"])]
    o = o[o.expiry >= CUTOFF] if check else o[o.expiry < CUTOFF]
    o = o[o.iv.notna() & o.vix.notna() & (o.iv > 0)].copy()
    if "rv20" not in o.columns:
        o["rv20"] = [E.rv20_close(t, date.fromisoformat(d)) for t, d in zip(o.ticker, o.sample_date)]
    o = o[o.rv20.notna()].copy()
    o["rv20"] = o.rv20.astype(float)
    return prep(o)


def prep(o):
    o = o.reset_index(drop=True)
    o["x"] = np.log(np.maximum(o.tau, 1.0 / E.SESSION_MIN) / 21.0)
    o["year"] = o.expiry.astype(str).str[:4]
    o["atm"] = o.z.abs() <= 0.5
    o["is_call"] = o.type == "C"
    o["otm"] = np.where(o.is_call, o.strike >= o.fwd, o.strike < o.fwd)
    return o


def v1_smile():
    p = E.params()
    return {k: float(p[k]) for k in SMILE_KEYS}


# ----------------------------------------------------------------------------------------------- ATM fit
def _design(A, tickers):
    cols, names = [], []
    lv, lr = np.log(A.vix.values / 100.0), np.log(np.maximum(A.rv20.values, E.RV_FLOOR))
    for t in tickers:
        m = (A.ticker.values == t).astype(float)
        cols += [m, m * lv, m * lr]
        names += [f"a_{t}", f"b_{t}", f"c_{t}"]
    cols += [A.x.values, A.x.values * np.log(A.vix.values / 20.0)]
    names += ["d", "e"]
    return np.column_stack(cols), names


def _ols(X, y, groups):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = y - X @ beta
    n, k = X.shape
    XtXi = np.linalg.pinv(X.T @ X)
    se = np.sqrt(np.maximum(np.diag(XtXi) * (u @ u) / max(n - k, 1), 0))
    meat = np.zeros((k, k))
    gs = pd.unique(groups)
    for g in gs:
        s = X[groups == g].T @ u[groups == g]
        meat += np.outer(s, s)
    G = len(gs)
    adj = G / max(G - 1, 1) * (n - 1) / max(n - k, 1)
    se_cl = np.sqrt(np.maximum(np.diag(XtXi @ meat @ XtXi) * adj, 0))
    return beta, u, se, se_cl


def fit_atm(P, smile, drop=DROP, passes=4):
    """Fit the ATM model on P's |z|<=0.5 points with the given smile. Returns (atm dict, report dict)."""
    A = P[P.atm]
    cnt = A.ticker.value_counts()
    tickers = sorted(t for t in cnt.index if cnt[t] >= MIN_ATM)
    A = A[A.ticker.isin(tickers)].reset_index(drop=True)
    if not tickers:
        raise ValueError("not enough ATM points to fit any ticker")
    X, names = _design(A, tickers)
    groups = (A.ticker + "|" + A.sample_date.astype(str)).values
    sq = np.sqrt(A.tau.values / 252.0)
    lk = np.log(A.strike.values / A.fwd.values)
    atm_hat = A.iv.values.copy()
    for _ in range(passes):
        z = lk / (atm_hat * sq)
        y = np.log(A.iv.values) - np.log(E.smile_mult(z, A.x.values, smile))
        beta, u, _, _ = _ols(X, y, groups)
        nd = int(np.floor(drop * len(y)))
        keep = np.ones(len(y), bool)
        if nd:
            keep[np.argsort(-np.abs(u))[:nd]] = False
        beta, u, se, se_cl = _ols(X[keep], y[keep], groups[keep])
        atm_hat = np.exp(X @ beta)
    c = dict(zip(names, map(float, beta)))
    atm = {"a": {t: c[f"a_{t}"] for t in tickers}, "b": {t: c[f"b_{t}"] for t in tickers},
           "c": {t: c[f"c_{t}"] for t in tickers}, "d": c["d"], "e": c["e"]}
    rep = {"names": names, "coef": list(map(float, beta)), "se": list(map(float, se)),
           "se_cluster": list(map(float, se_cl)), "n_atm": int(keep.sum()), "n_dropped": int((~keep).sum()),
           "n_clusters": int(len(pd.unique(groups[keep]))), "resid_sd": float(np.std(u, ddof=len(beta))),
           "n_by_ticker": {t: int(((A.ticker == t).values & keep).sum()) for t in tickers}}
    return atm, rep


# ----------------------------------------------------------------------------------------------- pricing
def predict(P, p2):
    """v2 IV and engine mid (engine forward and conventions, as v1_mid in iv_points.csv). NaN where the ticker
    has no v2 fit."""
    iv, mid = np.full(len(P), np.nan), np.full(len(P), np.nan)
    prev = (E.IV_MODEL, E._OVERRIDE_V2)
    E.set_params_v2(p2)
    E.set_iv_model("v2")
    try:
        for t, g in P.groupby("ticker"):
            if t not in p2["atm"]["a"]:
                continue
            i = g.index.values
            m, s, _, _ = E._price_arrays(t, g.spot.values, g.strike.values, g.is_call.values, g.tau.values,
                                         g.T_cal.values, g.vix.values, rv20=g.rv20.values)
            iv[i], mid[i] = s, m
    finally:
        E.set_iv_model(prev[0])
        E.set_params_v2(prev[1])
    return iv, mid


def fit_smile(P, atm, smile0):
    """Refit the smile on OTM points (dollar error, soft-L1 $0.05), ATM held at `atm`."""
    O = P[P.otm & P.ticker.isin(list(atm["a"]))].reset_index(drop=True)
    if len(O) < 2 * len(SMILE_KEYS):
        return dict(smile0), int(len(O))

    def res(xv):
        _, m = predict(O, {"atm": atm, "smile": dict(zip(SMILE_KEYS, map(float, xv)))})
        return m - O.close.values

    x0 = np.clip([smile0[k] for k in SMILE_KEYS], np.array(SMILE_LB) + 1e-6, np.array(SMILE_UB) - 1e-6)
    r = least_squares(res, x0, bounds=(SMILE_LB, SMILE_UB), loss="soft_l1", f_scale=0.05)
    return dict(zip(SMILE_KEYS, map(float, r.x))), int(len(O))


def fit_all(P, refit_smile):
    smile = v1_smile()
    atm, rep = fit_atm(P, smile)
    n_otm = 0
    if refit_smile:
        smile, n_otm = fit_smile(P, atm, smile)
        atm, rep = fit_atm(P, smile)
    return {"atm": atm, "smile": smile}, rep, n_otm


# ----------------------------------------------------------------------------------------------- errors
def error_table(P, iv2, mid2):
    """Per ticker and ATM/OTM: n, median |IV error| in vol points, price MAE $/share, v1 vs v2.
    Rows where v2 has no prediction are left out of both columns."""
    d = P.assign(iv2=iv2, mid2=mid2)
    d = d[d.iv2.notna()]
    d["set"] = np.where(d.atm, "ATM", "OTM")
    rows = []
    for (t, s), g in list(d.groupby(["ticker", "set"])) + [(("ALL", s), g) for s, g in d.groupby("set")]:
        rows.append(dict(ticker=t, set=s, n=len(g),
                         iv_medAE_v1=100 * np.median(np.abs(g.v1_iv - g.iv)),
                         iv_medAE_v2=100 * np.median(np.abs(g.iv2 - g.iv)),
                         px_MAE_v1=np.mean(np.abs(g.v1_mid - g.close)),
                         px_MAE_v2=np.mean(np.abs(g.mid2 - g.close)),
                         px_bias_v1=np.mean(g.v1_mid - g.close), px_bias_v2=np.mean(g.mid2 - g.close)))
    return pd.DataFrame(rows)


def loyo(P, refit_smile):
    """Leave-one-expiry-year-out within the fit data. Returns out-of-fold (iv2, mid2) arrays."""
    iv2, mid2 = np.full(len(P), np.nan), np.full(len(P), np.nan)
    for y in sorted(P.year.unique()):
        tr, te = P[P.year != y], P[P.year == y]
        try:
            p2, _, _ = fit_all(tr.reset_index(drop=True), refit_smile)
        except ValueError:
            continue
        a, b = predict(te.reset_index(drop=True), p2)
        iv2[te.index.values], mid2[te.index.values] = a, b
    return iv2, mid2


def _fmt(t):
    return t.to_string(index=False, float_format=lambda v: f"{v:.3f}")


# ----------------------------------------------------------------------------------------------- main
def run_fit(points, out):
    P = load_points(points, check=False)
    assert (P.expiry < CUTOFF).all()
    years = sorted(P.year.unique())
    print(f"fit data: {len(P)} usable points, expiries before {CUTOFF}, expiry years {years}")
    print(P.groupby(["ticker", "year"]).size().rename("n").to_string(), "\n")

    # smile choice by leave-one-year-out price MAE (needs at least 2 expiry years)
    smile_source, cv = "v1 (not refit)", {}
    if len(years) >= 2:
        for choice in (False, True):
            a, b = loyo(P, choice)
            ok = ~np.isnan(b)
            cv[choice] = (float(np.mean(np.abs(b[ok] - P.close.values[ok]))), int(ok.sum()), a, b)
        print(f"LOYO price MAE, all points: v1 smile {cv[False][0]:.4f} (n {cv[False][1]}), "
              f"refit smile {cv[True][0]:.4f} (n {cv[True][1]})")
        refit = cv[True][0] < cv[False][0] and cv[True][1] == cv[False][1]
        smile_source = "refit on 2018-2021 OTM points (lower LOYO price MAE)" if refit else \
            "v1 (refit did not lower LOYO price MAE)"
    else:
        refit = False
        print("only one expiry year: leave-one-year-out not possible, smile stays v1")
    p2, rep, n_otm = fit_all(P, refit)
    print(f"smile: {smile_source}: " + ", ".join(f"{k} {p2['smile'][k]:+.4f}" for k in SMILE_KEYS))

    print(f"\nATM fit: n {rep['n_atm']} (dropped {rep['n_dropped']}), clusters {rep['n_clusters']}, "
          f"resid sd {rep['resid_sd']:.4f} (ln IV); per ticker {rep['n_by_ticker']}")
    print(f"{'coef':8s} {'value':>9s} {'se':>8s} {'se_clust':>9s}")
    for n, c, s, sc in zip(rep["names"], rep["coef"], rep["se"], rep["se_cluster"]):
        print(f"{n:8s} {c:+9.4f} {s:8.4f} {sc:9.4f}")

    iv2, mid2 = predict(P, p2)
    print("\nIN-SAMPLE errors (IV in vol points = median |model - real| * 100; price $/share MAE and bias)")
    print(_fmt(error_table(P, iv2, mid2)))
    if refit in (True, False) and cv:
        a, b = cv[refit][2], cv[refit][3]
        print("\nLEAVE-ONE-EXPIRY-YEAR-OUT errors (v2 refit without the held-out year; v1 is fixed)")
        print(_fmt(error_table(P, a, b)))

    out_p = dict(p2)
    out_p["smile_source"] = smile_source
    out_p["se"] = {n: {"se": s, "se_cluster": sc} for n, s, sc in zip(rep["names"], rep["se"], rep["se_cluster"])}
    out_p["rv"] = {"window": E.RV_WINDOW, "annualise": 252, "ddof": 1, "floor": E.RV_FLOOR,
                   "fit_uses": "closes up to and including the sample date (16:00 observation)",
                   "engine_uses": "closes up to the previous session (rv20_prev)"}
    out_p["fit_info"] = {"created": date.today().isoformat(), "cutoff_expiry_lt": CUTOFF,
                         "n_points": int(len(P)), "n_atm_used": rep["n_atm"], "n_otm_smile": n_otm,
                         "n_by_ticker_year": {f"{t}_{y}": int(n) for (t, y), n in P.groupby(["ticker", "year"]).size().items()},
                         "expiry_years": years, "resid_sd_ln_iv": rep["resid_sd"],
                         "loyo_price_mae": {"v1_smile": cv[False][0], "refit_smile": cv[True][0]} if cv else None,
                         "note": "fitted on the real closes harvested so far; rerun when the harvest is complete"}
    with open(out, "w") as f:
        json.dump(out_p, f, indent=1)
    print(f"\nwrote {out}")


def run_check(points, params_path):
    with open(params_path) as f:
        p2 = json.load(f)
    P = load_points(points, check=True)
    assert (P.expiry >= CUTOFF).all()
    print(f"CHECK (pre-registered, one time): params {os.path.basename(params_path)} created "
          f"{p2.get('fit_info', {}).get('created')}, scored on {len(P)} usable points, expiries >= {CUTOFF}")
    missing = sorted(set(P.ticker) - set(p2["atm"]["a"]))
    if missing:
        print(f"no v2 fit for {missing}: left out")
    iv2, mid2 = predict(P, p2)
    print(_fmt(error_table(P, iv2, mid2)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="score saved v2 params on expiries >= 2022 (no refit)")
    ap.add_argument("--points", default=POINTS_PATH)
    ap.add_argument("--params", default=E.PARAMS_V2_PATH, help="params file read by --check")
    ap.add_argument("--out", default=E.PARAMS_V2_PATH, help="params file written by the fit")
    a = ap.parse_args(argv)
    if a.check:
        run_check(a.points, a.params)
    else:
        if os.path.abspath(a.out) == os.path.abspath(E.PARAMS_PATH):
            raise SystemExit("refusing to overwrite model_params.json (v1)")
        run_fit(a.points, a.out)


if __name__ == "__main__":
    main()
