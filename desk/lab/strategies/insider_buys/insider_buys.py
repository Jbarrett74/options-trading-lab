"""Do large stocks rise after their executives and directors buy shares with their own money?
Plan: desk/specs/insider_buys_2026-12-28.md (family insider_buys).

    python3 insider_buys.py PRICES.csv BUYS.csv.gz REPORTS.csv.gz --counts    checks and how often each rule fires, no result
    python3 insider_buys.py PRICES.csv BUYS.csv.gz REPORTS.csv.gz             the design run, 2013 to 2018

BUYS.csv.gz (extract.py): one row per filing, insider and stock, code P, original Form 4, officers and directors.
A filing of day d counts from the open of the first session after d. Prices, normal daily move, excess and t are those of after_report.py.
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "after_report"))
from after_report import Data, load, tstat  # noqa: E402

# name, sessions held
RULES = {"I1": ("2 or more insiders within 7 days, $100,000 together", 10), "I2": ("2 or more insiders within 7 days, $100,000 together", 20),
         "I4": ("chief executive or finance chief buys $100,000", 20)}  # I3 and I5 fired too rarely and were dropped before any result, see the plan
HURDLE, BAR, ENOUGH, PEERS = 0.25, 3.0, 100, 10
SPUN = {"DISCA": "2014-08-07", "DISCK": "2014-08-07", "BAX": "2015-07-01", "NI": "2015-07-02", "EBAY": "2015-07-20"}  # spin-offs not adjusted in the file


def signals(D, buys):
    """(rule, stock number, session T) from filings only. T is the last session on or before the filing day, the buy is at the open of T+1."""
    b = buys[buys.value_usd >= 10000].copy(); b["day"] = pd.to_datetime(b.filing_date); at = {x: i for i, x in enumerate(D.sym)}; out = []
    for sym, g in b.sort_values(["symbol", "day", "accession_number"]).groupby("symbol"):
        if sym not in at: continue
        j = at[sym]; last = {}
        for day in sorted(g.day.unique()):
            T = int(np.searchsorted(D.cal, str(day)[:10], "right")) - 1
            if T < 61 or str(day)[:10] > D.cal[-1]: continue
            w = lambda n: g[(g.day <= day) & (g.day > day - pd.Timedelta(days=n))]
            a, now = w(7), g[g.day == day]
            two = a.insider_cik.nunique() >= 2 and a.value_usd.sum() >= 1e5
            hit = {"I1": two, "I2": two, "I4": now[now.chief].groupby("insider_cik").value_usd.sum().max() >= 1e5 if now.chief.any() else False}
            for r, yes in hit.items():
                if yes and T - last.get(r, -999) >= RULES[r][1]: last[r] = T; out.append((r, j, T))
    return out


def outcome(D, j, T, h, reports, shift=0):
    """Excess over the average stock and over the 10 stocks with the closest 20-session return, in normal daily moves. None when a report falls in the hold."""
    a, e = T + shift, T + shift + h
    if e >= D.N or any(a < t <= e for t in reports.get(j, ())): return None
    s = SPUN.get(D.sym[j])
    if s and D.cal[max(T - 61, 0)] <= s <= D.cal[e]: return None
    x = D.excess(j, T, h, shift)
    if not x: return None
    past, r = D.C[T] / D.C[T - 20] - 1, D.C[e] / D.O[a + 1] - 1; ok = np.isfinite(past) & np.isfinite(r); ok[j] = False
    near = np.flatnonzero(ok)[np.argsort(np.abs(past[ok] - past[j]), kind="stable")[:PEERS]]
    return x[0], x[1], (r[j] - r[near].mean()) / D.sd[T - 1, j]


def main():
    pr, bu, rep = sys.argv[1:4]; counts = "--counts" in sys.argv; tb = load(pr); D = Data(*tb, rep)
    buys = pd.read_csv(bu); reports = {}
    for _, j, T in D.f: reports.setdefault(j, []).append(T)
    S = signals(D, buys); rows = []
    for r, j, T in S:
        x, p = outcome(D, j, T, RULES[r][1], reports), outcome(D, j, T, RULES[r][1], reports, 30)
        rows.append(dict(rule=r, symbol=D.sym[j], day=D.cal[T], month=D.cal[T][:7], ok=x is not None, x=x and x[0], pct=x and x[1], peer=x and x[2], late=p and p[0]))
    S1 = pd.DataFrame(rows)
    for cut in ("2014-12-31", "2015-12-31", "2016-12-30"):
        d2 = Data(*[t[t.index.astype(str).str[:10] <= cut] for t in tb], rep); a = {(r, d2.sym[j], d2.cal[T]) for r, j, T in signals(d2, buys[buys.filing_date <= cut])}
        b = {(r, D.sym[j], D.cal[T]) for r, j, T in S if D.cal[T] <= cut}; print(f"cut {cut}: {len(a)} signals, {'the same' if a == b else 'DIFFERENT ' + str(len(a ^ b))}")
    g = S1[S1.rule == "I2"].dropna(subset=["x"]); top = g[g.x >= g.x.median()]; print(f"cheating version: {top.x.mean():+.2f}, t {tstat(top.x, top.month):+.1f}")
    rng = np.random.default_rng(7); z = []
    while len(z) < 3000:
        j, T = int(rng.integers(len(D.sym))), int(rng.integers(61, D.N - 21)); q = outcome(D, j, T, 20, reports)
        if q: z.append((q[0], D.cal[T][:7]))
    print(f"3,000 random stock days: {np.mean([a for a, _ in z]):+.3f}, t {tstat([a for a, _ in z], [m for _, m in z]):+.2f}")
    for r, (name, h) in RULES.items():
        a = S1[S1.rule == r]; g = a[a.ok].dropna(subset=["x"])
        if counts: print(f"{r} {name}, {h} sessions: {len(a)} signals, {len(g)} usable, {g.symbol.nunique()} stocks, {g.month.nunique()} months"); continue
        x = g.x.astype(float); mid = sorted(g.day)[len(g) // 2]; hv = x[g.day < mid].mean(), x[g.day >= mid].mean(); t, tp = tstat(x, g.month), tstat(g.peer.astype(float), g.month); l = g.late.dropna().astype(float)
        ok = len(g) >= ENOUGH and x.mean() >= HURDLE and t >= BAR and tp >= 2 and min(hv) > 0
        print(f"{r} {name}, {h} | n {len(g)} | {x.mean():+.3f} normal days ({g.pct.astype(float).mean():+.2f}%) t {t:+.2f} | ahead {100 * (x > 0).mean():.0f}% | against 10 look-alikes {g.peer.astype(float).mean():+.3f} t {tp:+.2f} | halves {hv[0]:+.2f} {hv[1]:+.2f} | 30 sessions later {l.mean():+.3f} (n {len(l)}) | " + ("PASS" if ok else "too few" if len(g) < ENOUGH else "fail"))
    if not counts and len(sys.argv) > 4: S1.to_csv(sys.argv[4], index=False)


if __name__ == "__main__": main()
