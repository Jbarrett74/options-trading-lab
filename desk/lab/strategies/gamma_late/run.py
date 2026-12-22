"""Pre-registered test of dealer-gamma momentum. Spec: desk/specs/gamma_late_2026-12-22.md.

python3 run.py design                       all 8 variants on 2011-05-03 to 2017-12-29
python3 run.py validation L-N L-Q           named finalists only (one look)
python3 run.py holdout L-N                  named finalists only (one look)
Optional: --thr 0.0075 --delay 5 --early 5  information runs for finalists, never used to pick.
"""
import argparse, json, math, os, sys
from datetime import date, timedelta
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data as D
import fit_short as FS
E = FS.E

PER = {"design": ("2011-05-03", "2017-12-29"), "validation": ("2018-01-01", "2022-12-31"), "holdout": ("2023-01-01", "2026-12-11")}
REF, MAX_ASK, FEE, R, Q = 705.29, 0.59, 0.04, 0.04, 0.012
WIN = {"L": (360, 390), "D": (60, 355)}
PAR = json.load(open(os.path.join(HERE, "params_short.json")))["params"]
HW = E.params()["hw"]["SPY"]


def skip_day(x):
    nov = date(x.year, 11, 1)
    after_thanks = nov + timedelta((3 - nov.weekday()) % 7 + 22)
    first = x.replace(day=1)
    third_fri = first + timedelta((4 - first.weekday()) % 7 + 14)
    half = x == after_thanks or (x.month == 12 and x.day == 24) or (x.month == 7 and x.day == 3 and x.weekday() <= 3)
    return half or (x.month in (3, 6, 9, 12) and x == third_fri)


def triggers(win, thr=0.005, delay=0, early=0):
    """One row per usable session with r, direction, SPY entry and exit, and the gamma state known beforehand."""
    z = D.load(); days = z["days"]; d = D.daily().reindex(days); g = D.gamma().reindex(days)
    m0, m1 = WIN[win]
    sig, ks = D.last_close(z, m0)
    ent = D.at_open(z, m0 + delay)
    ex, kx = D.last_close(z, m1 - early)
    dts = [date.fromisoformat(x) for x in days]
    t = pd.DataFrame(dict(day=days, prev=d.prev_close.values, sig=sig, entry=ent, exit=ex, gex=g.gex_prev.values,
                          low=(g.low20_prev == True).values))
    t["next"] = [b for b in dts[1:]] + [dts[-1] + timedelta(3 if dts[-1].weekday() == 4 else 1)]
    ok = np.array([not skip_day(x) for x in dts]) & (days >= "2011-05-03") & (ks >= m0 - 10) & (kx >= m1 - early - 10)
    t = t[ok & t.gex.notna() & t.entry.notna() & t.prev.notna()].copy()
    t["r"] = t.sig / t.prev - 1
    t = t[t.r.abs() >= thr].copy()
    t["dir"] = np.sign(t.r).astype(int)
    t["N"], t["Q"] = t.gex < 0, t.low
    t["P"], t["A"] = ~t.N & ~t.Q, True
    t["bps"] = t.dir * (t.exit / t.entry - 1) * 1e4
    return t


def mid(S, K, vix, tau, T, same, call):
    F = S * math.exp((R - Q) * T)
    s, z = FS.surface(PAR, vix, tau, F, np.asarray(K, float), same)
    return FS.bs(F, np.asarray(K, float), s, call), z


def half(m, z, vix):
    return np.maximum(np.maximum(HW["h1"] * m + HW["h2"] * m * np.abs(z), 0.01), 0.02 if vix >= 30 else 0.0)


def trade(row, win, call, delay=0, early=0):
    """P&L in dollars of one contract at costs x1.0 and x1.5, plus the strike and the entry ask."""
    d = date.fromisoformat(row.day); sc = REF / row.prev
    S0, S1, same = row.entry * sc, row.exit * sc, win == "D"
    m0, m1 = WIN[win]; m0, m1 = m0 + delay, m1 - early
    T = 0.0 if same else (row.next - d).days / 365
    left = lambda m: (1 - PAR["w_on"]) * (390 - m) / 390 + (0 if same else 1)
    v0, v1 = E.vix_est(d, row.entry), E.vix_est(d, row.exit)
    K = (math.floor(S0) + 1 + np.arange(500)) if call else (math.ceil(S0) - 1 - np.arange(500))
    p0, z0 = mid(S0, K, v0, left(m0), T, same, call)
    h0 = half(p0, z0, v0); ask = np.ceil((p0 + h0) * 100 - 1e-6) / 100
    if not (ask <= MAX_ASK).any():
        return [np.nan] * 5  # no contract fits the $60 cap, so no trade
    k = int(np.argmax(ask <= MAX_ASK))
    p1, z1 = mid(S1, K[k], v1, left(m1), T, same, call); h1 = half(p1, z1, v1)
    out = []
    for c in (1.0, 1.5):
        buy = math.ceil((p0[k] + c * h0[k]) * 100 - 1e-6) / 100
        sell = max(0.0, math.floor((float(p1) - c * float(h1)) * 100 + 1e-6) / 100)
        out.append(100 * (sell - buy) - 2 * FEE * c)
    return out + [int(K[k]), float(ask[k]), float(p1) - float(p0[k])]


def tstats(x, months):
    x = np.asarray(x, float); n = len(x); m = x.mean(); se = x.std(ddof=1) / math.sqrt(n)
    u = pd.Series(x - m).groupby(np.asarray(months)).sum(); G = len(u)
    sc = math.sqrt((u ** 2).sum() / n ** 2 * G / (G - 1)) if G > 1 else float("nan")
    return m, se, sc, m / se, m / sc


def price_all(t, win, **kw):
    a = [trade(r, win, r.dir > 0, **kw) for r in t.itertuples()]
    b = [trade(r, win, r.dir < 0, **kw) for r in t.itertuples()]
    t = t.copy()
    t[["pnl", "pnl15", "K", "ask", "dmid"]] = a
    t["mirror"] = [x[0] for x in b]
    lost = t.pnl.isna() | t.mirror.isna()
    if lost.any():
        print(f"no contract fits the cap on {int(lost.sum())} days: {t.day[lost].tolist()[:10]}")
    assert t.ask.max() <= MAX_ASK and t.pnl.min() >= -100 * MAX_ASK - 2 * FEE - 1e-9
    return t[~lost]


def line(name, t):
    mo = t.day.str[:7]; m, se, sc, tp, tc = tstats(t.pnl, mo); b = tstats(t.bps, mo)
    e = tstats((t.pnl - t.mirror) / 2, mo)
    eq = 1000 + t.sort_values("day").pnl.cumsum(); dd = (eq.cummax().clip(lower=1000) - eq).max()
    return dict(variant=name, n=len(t), bps=b[0], bps_t=min(b[3], b[4], key=abs), pnl=m, sd=t.pnl.std(), t=min(tp, tc, key=abs), t_plain=tp, t_month=tc,
                pnl15=t.pnl15.mean(), win=(t.pnl > 0).mean(), median=t.pnl.median(), at_mid=100 * t.dmid.mean(), mirror=t.mirror.mean(),
                vs_mirror=e[0], vs_mirror_t=min(e[3], e[4], key=abs), avg_ask=t.ask.mean(), worst=t.pnl.min(), best=t.pnl.max(), drawdown=dd)


def excess(a, b):
    x, y = tstats(a.pnl, a.day.str[:7]), tstats(b.pnl, b.day.str[:7])
    return x[0] - y[0], min((x[0] - y[0]) / math.hypot(x[1], y[1]), (x[0] - y[0]) / math.hypot(x[2], y[2]), key=abs)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("period", choices=list(PER)); ap.add_argument("names", nargs="*")
    ap.add_argument("--thr", type=float, default=0.005); ap.add_argument("--delay", type=int, default=0); ap.add_argument("--early", type=int, default=0)
    a = ap.parse_args(); lo, hi = PER[a.period]
    if a.period != "design" and not a.names:
        sys.exit("name the finalists")
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    rows, ex = [], []
    for win in "LD":
        want = [v for v in "NQPA" if not a.names or f"{win}-{v}" in a.names]
        if not want:
            continue
        t = triggers(win, a.thr, a.delay, a.early); t = t[(t.day >= lo) & (t.day <= hi)]
        t = price_all(t, win, delay=a.delay, early=a.early)
        t.to_csv(os.path.join(HERE, "cache", f"trades_{win}_{a.period}_{a.thr}_{a.delay}_{a.early}.csv"), index=False)
        for v in want:
            rows.append(line(f"{win}-{v}", t[t[v]]))
            if v in "NQ":
                ex.append((f"{win}-{v} minus control P", *excess(t[t[v]], t[t.P])))
    print(a.period, lo, hi, vars(a))
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    for x in ex:
        print(f"{x[0]}: {x[1]:+.2f} t {x[2]:.2f}")
