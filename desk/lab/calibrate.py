"""Fit the engine's option model to real Robinhood quotes and measure its error on held-out dates.

Quote sources (all real Robinhood bid/ask, SPY/QQQ/IWM, expiries 0 to 45 calendar days):
  1. data/chain_snapshot_2026-12-11.csv   Friday 12/11 close values (quoted about 4:15pm ET), spot = put-call parity.
  2. paper_trading/gex/gex_*.csv           chain pulls 2026-11-11 .. 12-10. Quote time = per-row updated_at (rows more
     than 5 minutes from the file median are dropped as stale). Files without updated_at: 12-07 = 16:00 ET (written
     after the close), 12-10 SPY = 10:08 ET (STATUS.md); IWM/QQQ 11-11 skipped (time not found). Spot = parity.
  3. paper_trading/log.csv                 legs written as "732P 12.21/12.32" (both sides). Time from "at h:mm am/pm ET"
     or the previous row on the same date; spot from "SPY 731.98" in the text, else the 5-minute bar at that time.
Held out: every 3rd quote date (sorted), except 2026-12-11 which stays in training.
VIX input: engine.vix_est (previous VIX close scaled by the move since the previous close), the same estimator the
backtests use, so the error includes VIX estimation error.

Run: python3 desk/lab/calibrate.py   -> data/calib_quotes.csv, data/model_params.json, data/calibration_errors.csv
"""
import json
import math
import os
import re
import sys
from datetime import date, datetime

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E  # noqa: E402

PT = os.path.join(E.REPO, "paper_trading")
TICK = ("SPY", "QQQ", "IWM")
BUCKETS = [(0, 0, "0"), (1, 2, "1-2"), (3, 7, "3-7"), (8, 14, "8-14"), (15, 30, "15-30"), (31, 45, "31-45")]


def bucket(d):
    for lo, hi, name in BUCKETS:
        if lo <= d <= hi:
            return name
    return None


def parity_spot(g, ticker, qt):
    """Spot implied by put-call parity on the 3 strikes nearest ATM of the nearest expiry with both sides."""
    for e in sorted(g.expiry.unique()):
        h = g[g.expiry == e]
        c = h[h.cp == "C"].groupby("K").mid.mean()
        p = h[h.cp == "P"].groupby("K").mid.mean()
        k = c.index.intersection(p.index)
        if len(k) < 2:
            continue
        T = E.cal_years(qt, e)
        best = (c[k] - p[k]).abs().sort_values().index[:3]
        F = np.median([K + (c[K] - p[K]) * math.exp(E.R * T) for K in best])
        return float(F * math.exp(-(E.R - E.Q[ticker]) * T))
    return None


def load_snapshot():
    s = pd.read_csv(os.path.join(E.DATA, "chain_snapshot_2026-12-11.csv"))
    out = pd.DataFrame({
        "source": "snapshot", "ticker": s.ticker, "qtime": pd.to_datetime(s.quote_time_et),
        "expiry": [date.fromisoformat(x) for x in s.expiry], "cp": s.type.str[0].str.upper(), "K": s.strike,
        "bid": s.bid, "ask": s.ask, "spot": s.spot_parity})
    # all quotes of one ticker share the median quote time
    out["qtime"] = out.groupby("ticker").qtime.transform("median").dt.floor("min")
    return out


def load_gex():
    rows = []
    for f in sorted(os.listdir(os.path.join(PT, "gex"))):
        m = re.match(r"gex_(?:(SPY|QQQ|IWM)_)?(\d{4}-\d{2}-\d{2})\.csv$", f)
        if not m:
            continue
        tkr, fdate = m.group(1) or "SPY", m.group(2)
        g = pd.read_csv(os.path.join(PT, "gex", f))
        g = g[g.bid.notna() & g.ask.notna()].copy()
        if "updated_at" in g and g.updated_at.notna().any():
            t = pd.to_datetime(g.updated_at, utc=True, format="ISO8601").dt.tz_convert("America/New_York").dt.tz_localize(None)
            med = t.median()
            g = g[(t - med).abs() <= pd.Timedelta(minutes=5)]
            qt = med.floor("min").to_pydatetime()
        elif fdate == "2026-12-07":
            qt = datetime(2026, 12, 7, 16, 0)
        elif fdate == "2026-12-10" and tkr == "SPY":
            qt = datetime(2026, 12, 10, 10, 8)
        else:
            continue  # quote time not found
        d = pd.DataFrame({"source": "gex:" + f, "ticker": tkr, "qtime": qt,
                          "expiry": [date.fromisoformat(str(x)) for x in g.expiry],
                          "cp": g.type.str[0].str.upper(), "K": g.strike.astype(float), "bid": g.bid, "ask": g.ask})
        d["mid"] = (d.bid + d.ask) / 2
        d["spot"] = parity_spot(d, tkr, qt)
        rows.append(d.drop(columns="mid"))
    return pd.concat(rows)


LEG = re.compile(r"(\d+(?:\.\d+)?)([CP]) (\d+\.\d+)/(\d+\.\d+)")
TIME = re.compile(r"(\d{1,2}):(\d{2})\s*(am|pm)\s*ET")


def _bar_price(tkr, qt):
    f = os.path.join(E.DATA, f"{tkr.lower()}_5min.csv")
    b = pd.read_csv(f)
    ts = pd.to_datetime(b.ts, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    k = ts.searchsorted(pd.Timestamp(qt), side="right") - 1
    if k < 0 or ts.iloc[k].date() != qt.date():
        return None
    return float(b.c.iloc[k])


def load_log():
    lg = pd.read_csv(os.path.join(PT, "log.csv"), dtype=str).fillna("")
    out, last_time = [], {}
    for _, r in lg.iterrows():
        tm = TIME.search(r.legs) or TIME.search(r.price)
        if tm:
            h = int(tm.group(1)) % 12 + (12 if tm.group(3) == "pm" else 0)
            last_time[r.date] = (h, int(tm.group(2)))
        if r.ticker not in TICK or "post-close" in r.legs:
            continue
        legs = LEG.findall(r.legs)
        ex = re.search(r"exp (\d{4}-\d{2}-\d{2})", r.structure)
        if not legs or not ex or r.date not in last_time:
            continue
        d = date.fromisoformat(r.date)
        qt = datetime(d.year, d.month, d.day, *last_time[r.date])
        sm = re.search(r"\b%s (\d{2,4}\.\d{1,2})\b" % r.ticker, r.reason)
        spot = float(sm.group(1)) if sm else _bar_price(r.ticker, qt)
        if spot is None:
            continue
        for K, cp, b, a in legs:
            out.append(dict(source="log", ticker=r.ticker, qtime=qt, expiry=date.fromisoformat(ex.group(1)), cp=cp,
                            K=float(K), bid=float(b), ask=float(a), spot=spot))
    return pd.DataFrame(out)


def build_quotes():
    q = pd.concat([load_snapshot(), load_gex(), load_log()], ignore_index=True)
    q["qtime"] = pd.to_datetime(q.qtime)
    q = q[q.spot.notna() & (q.ask > q.bid) & (q.bid >= 0)]
    q = q.drop_duplicates(["ticker", "qtime", "expiry", "cp", "K"], keep="first").reset_index(drop=True)
    q["qdate"] = q.qtime.dt.date
    q["dte"] = [(e - d).days for e, d in zip(q.expiry, q.qdate)]
    q = q[(q.dte >= 0) & (q.dte <= 45)]
    parts = [E.tau_parts(t.to_pydatetime(), e) for t, e in zip(q.qtime, q.expiry)]
    q["frac"], q["nafter"] = [a for a, b in parts], [b for a, b in parts]
    q["tau"] = E.tau_from_parts(q.frac, q.nafter, 0.0)
    q["T"] = [E.cal_years(t.to_pydatetime(), e) for t, e in zip(q.qtime, q.expiry)]
    q = q[q.tau >= 15 / 390.0]
    q = q[np.abs(np.log(q.K / q.spot)) < 0.15].reset_index(drop=True)
    q["mid"] = (q.bid + q.ask) / 2
    q["half"] = (q.ask - q.bid) / 2
    q["otm"] = np.where(q.cp == "C", q.K >= q.spot, q.K <= q.spot)
    dates = sorted(q.qdate.unique())
    hold = {d for i, d in enumerate(dates) if i % 3 == 1 and d != date(2026, 12, 11)}
    q["split"] = np.where(q.qdate.isin(hold), "holdout", "train")
    return q


def fit_beta():
    s = E._daily("SPY").close
    v = E._vix_series()
    j = pd.concat([s, v], axis=1, keys=["s", "v"]).dropna()
    j = j[j.index >= date(2005, 1, 1)]
    x, y = np.log(j.s).diff().dropna(), np.log(j.v).diff().dropna()
    return float(np.polyfit(x, y, 1)[0])


def model_mid(q, p):
    E.set_params(p)
    q["tau"] = E.tau_from_parts(q.frac.values, q.nafter.values, p["w_on"])
    out = np.zeros(len(q))
    zz = np.zeros(len(q))
    for t in TICK:
        m = (q.ticker == t).values
        if m.any():
            mid, sig, z, _ = E._price_arrays(t, q.spot.values[m], q.K.values[m], (q.cp == "C").values[m],
                                             q.tau.values[m], q["T"].values[m], q.vix.values[m])
            out[m], zz[m] = mid, z
    return out, zz


NAMES = ["lev_SPY", "lev_QQQ", "lev_IWM", "b_term", "b_term_vix", "s1", "s2_put", "s2_call", "s1_term", "w_on"]


def to_params(x, beta, hw=None):
    return {"beta_vix": beta, "level": {"SPY": x[0], "QQQ": x[1], "IWM": x[2]}, "b_term": x[3], "b_term_vix": x[4],
            "s1": x[5], "s2_put": x[6], "s2_call": x[7], "s1_term": x[8], "w_on": x[9],
            "hw": hw or E.DEFAULT_PARAMS["hw"]}


def fit(q, beta):
    tr = q[(q.split == "train") & q.otm].reset_index(drop=True)

    def res(x):
        m, _ = model_mid(tr, to_params(x, beta))
        return m - tr.mid.values

    x0 = [0.9, 1.1, 1.2, 0.0, 0.0, -0.1, 0.02, 0.02, 0.0, 0.2]
    lb = [0.3, 0.3, 0.3, -0.3, -0.5, -0.6, -0.05, -0.05, -0.2, 0.0]
    ub = [2.5, 2.5, 2.5, 0.3, 0.5, 0.4, 0.3, 0.3, 0.2, 0.6]
    r = least_squares(res, x0, bounds=(lb, ub), loss="soft_l1", f_scale=0.05)
    p = to_params(list(map(float, r.x)), beta)
    # half-width: per ticker, on modeled mid and z, all train quotes
    m, z = model_mid(q, p)
    q["model_mid"], q["z"] = m, z
    hw = {}
    for t in TICK:
        d = q[(q.split == "train") & (q.ticker == t)]
        X = np.c_[np.ones(len(d)), d.model_mid, d.model_mid * np.abs(d.z), np.sqrt(d.model_mid.clip(0)) / np.sqrt(d.tau)]

        def rh(c, X=X, y=d.half.values):  # noqa: B023
            return X @ c - y
        c = least_squares(rh, [0.005, 0.005, 0.0, 0.0], bounds=(0, np.inf), loss="soft_l1", f_scale=0.02).x
        hw[t] = dict(zip(["h0", "h1", "h2", "h3"], map(float, c)))
    p["hw"] = hw
    return p


def spreads(q, width):
    """All same-time verticals of a given width: long the dearer leg (higher put / lower call strike)."""
    rows = []
    for key, g in q.groupby(["ticker", "qtime", "expiry", "cp"]):
        g = g.set_index("K")
        for K in g.index:
            K2 = K + width
            if K2 not in g.index:
                continue
            hi, lo = g.loc[K2], g.loc[K]
            lng, sht = (hi, lo) if key[3] == "P" else (lo, hi)
            rows.append(dict(ticker=key[0], qtime=key[1], dte=hi.dte, split=hi.split, K=K, cp=key[3],
                             real_mid=lng.mid - sht.mid, model_mid=lng.model_mid - sht.model_mid,
                             real_nat=lng.ask - sht.bid, model_nat=lng.model_ask - sht.model_bid,
                             otm=bool(lng.otm and sht.otm)))
    return pd.DataFrame(rows)


def error_table(q, split):
    qq = q[q.split == split]
    s1, s5 = spreads(qq, 1.0), spreads(qq, 5.0)
    out = []
    for lo, hi, name in BUCKETS + [(0, 45, "all")]:
        a = qq[(qq.dte >= lo) & (qq.dte <= hi)]
        b = s1[(s1.dte >= lo) & (s1.dte <= hi)] if len(s1) else s1
        c = s5[(s5.dte >= lo) & (s5.dte <= hi)] if len(s5) else s5
        e1 = (b.model_mid - b.real_mid) if len(b) else pd.Series(dtype=float)
        en = (b.model_nat - b.real_nat) if len(b) else pd.Series(dtype=float)
        e5 = (c.model_mid - c.real_mid) if len(c) else pd.Series(dtype=float)
        el = a.model_mid - a.mid
        f = lambda s, fn: round(float(fn(s)), 3) if len(s) else "not found"  # noqa: E731
        out.append(dict(split=split, dte=name, n_legs=len(a), leg_mid_mae=f(el.abs(), np.mean),
                        leg_mid_bias=f(el, np.mean), n_1wide=len(b), w1_mid_mae=f(e1.abs(), np.mean),
                        w1_mid_p90=f(e1.abs(), lambda s: np.quantile(s, 0.9)), w1_mid_bias=f(e1, np.mean),
                        w1_nat_mae=f(en.abs(), np.mean), w1_nat_median=f(en.abs(), np.median),
                        w1_nat_bias=f(en, np.mean),
                        w1_nat_mae_otm=f(en[b.otm].abs() if len(b) else en, np.mean), n_5wide=len(c), w5_mid_mae=f(e5.abs(), np.mean),
                        w5_mid_p90=f(e5.abs(), lambda s: np.quantile(s, 0.9)),
                        half_mae=f((a.model_half - a.half).abs(), np.mean)))
    return pd.DataFrame(out)


def main():
    q = build_quotes()
    beta = fit_beta()
    E.set_params(to_params([1, 1, 1, 0, 0, 0, 0, 0, 0, 0], beta))
    q["vix"] = [E.vix_est(t.date(), s, k) for t, s, k in zip(q.qtime, q.spot, q.ticker)]
    q = q[q.vix.notna()].reset_index(drop=True)
    p = fit(q, beta)
    m, z = model_mid(q, p)
    q["model_mid"], q["z"] = m, z
    half = np.zeros(len(q))
    for t in TICK:
        k = (q.ticker == t).values
        half[k] = E.half_width(t, m[k], z[k], q.tau.values[k])
    bid, ask = E._quote(m, half, 1.0)
    q["model_half"], q["model_bid"], q["model_ask"] = half, bid, ask
    p["fit_info"] = {"n_quotes": int(len(q)), "n_train_otm": int(((q.split == "train") & q.otm).sum()),
                     "holdout_dates": sorted(str(d) for d in q[q.split == "holdout"].qdate.unique()),
                     "quote_dates": sorted(str(d) for d in q.qdate.unique()), "r": E.R, "q": E.Q,
                     "created": str(date.today())}
    E.set_params(None)
    with open(E.PARAMS_PATH, "w") as f:
        json.dump(p, f, indent=1)
    E.reload_params()
    q.to_csv(os.path.join(E.DATA, "calib_quotes.csv"), index=False)
    err = pd.concat([error_table(q, "holdout"), error_table(q, "train")])
    err.to_csv(os.path.join(E.DATA, "calibration_errors.csv"), index=False)
    print(json.dumps({k: v for k, v in p.items() if k != "fit_info"}, indent=1))
    print(q.groupby(["source" if False else "ticker", "split"]).size())
    print(q.groupby(q.source.str.split(":").str[0]).size())
    print(err.to_string(index=False))


if __name__ == "__main__":
    main()
