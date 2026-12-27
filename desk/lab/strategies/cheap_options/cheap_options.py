"""Test 5 of desk/specs/closest_kinds_2026-12-27.md (amendment 2): do options that look cheap against the stock's own swings pay better?
    python3 cheap_options.py
closes.csv.gz: Robinhood daily closes, split-adjusted. implied.csv.gz: Cboe 30-day implied volatility indexes, closes,
from https://cdn.cboe.com/api/global/us_indices/daily_prices/<name>_History.csv"""
import math, os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); N, T = 21, 30 / 365
PAIR = dict(VIX="SPY", VXN="QQQ", RVX="IWM", VXD="DIA", VXAPL="AAPL", VXAZN="AMZN", VXGOG="GOOGL", VXGS="GS", VXIBM="IBM", VXEEM="EEM", VXEWZ="EWZ", VXGDX="GDX", VXSLV="SLV", GVZ="GLD", OVX="USO", VXFXI="FXI", VXTLT="TLT", VXHYG="HYG")
BASE, HARD = .0265, .04
PER = dict(design=("0000", "2017-12-31"), validation=("2018-01-01", "2022-12-31"), holdout=("2023-01-01", "9999"))

C = pd.read_csv(f"{HERE}/closes.csv.gz", index_col="date"); V = pd.read_csv(f"{HERE}/implied.csv.gz", index_col="date").reindex(C.index).rename(columns=PAIR)[list(PAIR.values())]; C = C[V.columns]
r = np.log(C / C.shift(1)); H = {n: r.rolling(n).std() * math.sqrt(252) * 100 for n in (20, 60, 252)}
cost = V.map(lambda s: 2 * math.erf(s / 100 * math.sqrt(T) / 2 / math.sqrt(2)) if s > 0 else np.nan)            # price of call plus put, share of the stock's price
G = 55 * ((C.shift(-N) / C - 1).abs() / cost - 1)                                                              # before costs
ok = G.notna() & H[252].notna()


def low(X, q): return X.le(X.shift(1).rolling(756, min_periods=504).quantile(q))


A, B = V / H[60], V / H[252]; av = A.where(ok); names = av.notna().sum(axis=1) >= 10
SIG = dict(C1=(H[20] >= V) & (H[60] >= V), C2=low(A, .2), C3=low(B, .2), C4=av.rank(axis=1, method="first").le(3).where(names, False).astype(bool), C5=low(V, .1))
NAME = dict(C1="last 20 and 60 sessions at least as wild as implied (in use)", C2="implied over 60-session swings, lowest 20% of its past", C3="implied over 252-session swings, lowest 20% of its past", C4="the 3 names with the lowest implied over 60-session swings", C5="implied vol in the lowest 10% of its past")
quarter = np.array([f"{d[:4]}Q{(int(d[5:7]) - 1) // 3 + 1}" for d in C.index]); day = C.index.to_numpy()


def ct(x, c):
    x = np.asarray(x, float); n = len(x); g = pd.Series(x - x.mean()).groupby(np.asarray(c)).sum().to_numpy()
    return (x.mean(), x.mean() / (math.sqrt(len(g) / (len(g) - 1) * (g ** 2).sum()) / n)) if n > 2 and len(g) > 1 else (float("nan"),) * 2


def measure(S, a, b):
    m = (day >= a) & (day <= b); g = G[m].where(ok[m]); e = g - g.mean(); s = S[m].fillna(False).astype(bool) & ok[m]; i, j = np.nonzero(s.to_numpy()); q = quarter[m][i]; x = g.to_numpy()[i, j]
    if len(x) < 30: return None
    net, t = ct(x - 55 * BASE, q); ex, te = ct(e.to_numpy()[i, j], q); return dict(n=len(x), quarters=len(set(q)), names=len(set(j)), net=net, t=t, hard=(x - 55 * HARD).mean(), extra=ex, te=te, won=100 * (x > 55 * BASE).mean(), e=e.to_numpy()[i, j], q=q)


def show(k, p, d): print(f"   {p:10s} buy days {d['n']:5d}, quarters {d['quarters']:2d}, names {d['names']:2d} | {d['net']:+6.2f} on $55, t {d['t']:+.2f}, hard costs {d['hard']:+6.2f}, won {d['won']:.0f}% | against ordinary days {d['extra']:+6.2f}, t {d['te']:+.2f}")


if __name__ == "__main__":
    rng = np.random.default_rng(1); fut = r.rolling(N).std().shift(-N) * math.sqrt(252) * 100; cheat = (V / fut); cheat = cheat.le(cheat.quantile(.2)); rand = pd.DataFrame(rng.random(G.shape) < .2, index=G.index, columns=G.columns); a, b = PER["design"]
    print("checks on the design period:"); show("", "cheating", measure(cheat, a, b)); show("", "random 20%", measure(rand, a, b)); print("ordinary days, every session:"); allD = pd.DataFrame(True, index=G.index, columns=G.columns)
    for p, (a, b) in PER.items():
        if p == "design" or True: show("", p, measure(allD, a, b)) if p == "design" else None
    keep = []
    for k, S in SIG.items():
        d = measure(S, *PER["design"]); good = d["net"] > 0 and d["hard"] > 0 and d["t"] >= 3 and d["extra"] > 0 and d["te"] >= 2; print(f"{k} {NAME[k]}"); show(k, "design", d); print("   design:", "PASS" if good else "fail")
        if good: keep.append(k)
        if good or k == "C1":
            m = {p: measure(S, *PER[p]) for p in ("validation", "holdout")}; [show(k, p, x) for p, x in m.items() if x]
            if k == "C1":
                e = [d] + [x for x in m.values() if x]; al, ta = ct(np.concatenate([x["e"] for x in e]), np.concatenate([x["q"] for x in e])); neg = sum(x["extra"] < 0 for x in e)
                print(f"   all years: extra {al:+.2f}, t {ta:+.2f} -> the filter in use:", "KEEP" if neg == 0 and ta >= 2 else "DROP" if neg >= 2 else "not shown to help, keep only to save work")
    print("passed design:", keep or "none")
