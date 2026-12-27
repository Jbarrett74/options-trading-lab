"""Test 4 of desk/specs/closest_kinds_2026-12-27.md (amendment 1): does the US market bounce after a sharp drop?
    python3 -I drop_market.py <F-F_Research_Data_Factors_daily.csv>     (source in ../report_season/report_season.py)"""
import math, sys
import numpy as np, pandas as pd
rows = []
for l in open(sys.argv[1], encoding="latin-1"):
    p = l.split(",")
    if len(p) >= 5 and p[0].strip().isdigit() and len(p[0].strip()) == 8: rows.append((p[0].strip(), float(p[1]), float(p[4])))
D = pd.DataFrame(rows, columns=["d", "x", "rf"]); D["tot"] = D.x + D.rf; X = D.x.to_numpy(); V = D.x.rolling(60).std().to_numpy(); L = np.r_[0, np.cumsum(np.log1p(X / 100))]
used, last = [], -99
for i in np.flatnonzero(D.tot.to_numpy() <= -1.0):
    if i >= 60 and i - last > 10: used.append(i); last = i
used = np.array(used)


def ct(x, c):
    x = np.asarray(x, float); g = pd.Series(x - x.mean()).groupby(np.asarray(c)).sum().to_numpy(); return x.mean(), x.mean() / (math.sqrt(len(g) / (len(g) - 1) * (g ** 2).sum()) / len(x))


def line(h, a, b):
    s = D.d.str[:4].astype(int).to_numpy(); per = (s >= a) & (s <= b); u = used[(per[used]) & (used + h < len(D))]; base = 100 * (math.exp(np.log1p(X[per] / 100).mean() * h) - 1)
    r = 100 * (np.exp(L[u + 1 + h] - L[u + 1]) - 1) - base; q = D.d.iloc[u].str[:4] + "Q" + ((D.d.iloc[u].str[4:6].astype(int) - 1) // 3 + 1).astype(str); m, t = ct(r, q); z = (r / V[u]).mean()
    print(f"   {a} to {b}: drops {len(u):4d} | next {h:2d} sessions {m:+.3f}% against an average {h}-session stretch of {base:+.2f}% | t {t:+.2f} | {z:+.3f} of a normal day | ahead {100*(r>0).mean():.0f}%"); return m, t, z


for name, h in (("M1", 5), ("M2", 12)):
    print(name); m, t, z = line(h, 1970, 2004); a, *_ = line(h, 1970, 1987); b, *_ = line(h, 1988, 2004)
    print("   VERDICT:", "PASS" if min(a, b) > 0 and t >= 3 and z >= .25 else "hint" if min(a, b) > 0 and t >= 2 else "fail"); print("   for information:"); [line(h, *p) for p in ((1926, 1969), (2005, 2017), (2018, 2026))]
