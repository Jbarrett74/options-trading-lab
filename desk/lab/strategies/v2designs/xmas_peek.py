"""Christmas seasonal peek, SPY raw daily closes 2000-2025 (2026-12-18).

In-sample look, not a PREREG test (26 trades can never reach gate 2).
Every window starts on or after the December ex-dividend Friday (SPY goes
ex on the third Friday), so raw closes need no dividend fix. Do not use
Robinhood adjustment_type 'all' daily bars instead: see desk/notes/data_quality.md.
Run from the repo root: python3 desk/lab/strategies/v2designs/xmas_peek.py
"""
import pandas as pd
from math import comb, sqrt

c = pd.read_csv("desk/lab/data/spy_daily.csv", parse_dates=["date"]).set_index("date").sort_index().close
D = c.index
base = c[(D >= "2000-01-01") & (D <= "2025-12-31")]


def third_friday(y):
    f = pd.Timestamp(y, 12, 1)
    return f + pd.Timedelta(days=(4 - f.weekday()) % 7 + 14)


def windows(n):
    return (base.shift(-n) / base - 1).dropna()


def binom_p(k, n, p):  # one-sided P(X >= k)
    return sum(comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k, n + 1))


rows = []
for y in range(2000, 2026):
    tf = D[D <= third_friday(y)][-1]
    pre_end = D[D < pd.Timestamp(y, 12, 25)][-1]
    ye = D[D <= pd.Timestamp(y, 12, 31)][-1]
    dec, jan = D[D.year == y], D[D.year == y + 1]
    n_pre = int(((D > tf) & (D <= pre_end)).sum())
    rows.append(dict(year=y, n_pre=n_pre,
                     exp_to_xmas=c[pre_end] / c[tf] - 1,
                     exp_to_ye=c[ye] / c[tf] - 1,
                     santa=c[jan[1]] / c[dec[-6]] - 1))
t = pd.DataFrame(rows).set_index("year")

out = []
# 1. December expiration close to the last close before Christmas (variable length, 1-5 sessions)
r = t.exp_to_xmas
bm = sum(windows(n).mean() for n in t.n_pre) / len(t)
bu = sum((windows(n) > 0).mean() for n in t.n_pre) / len(t)
up = int((r > 0).sum())
out.append(f"Expiration Friday close to last close before Christmas: mean {r.mean()*100:+.2f}%, up {up}/26; "
           f"random windows of the same length {bm*100:+.2f}%, up {bu:.0%}; binomial p {binom_p(up, 26, bu):.2f}; "
           f"2013-2025 up {(r.loc[2013:] > 0).sum()}/13; worst {r.idxmin()} {r.min()*100:+.2f}%, best {r.idxmax()} {r.max()*100:+.2f}%")
# 2. Santa window and 3. expiration close to Dec 31
for col, n, label in [("santa", 7, "Santa window (last 5 Dec + first 2 Jan)"), ("exp_to_ye", 8, "Expiration Friday close to Dec 31")]:
    r, b = t[col], windows(n)
    up = int((r > 0).sum())
    tt = (r.mean() - b.mean()) / (r.std(ddof=1) / sqrt(len(r)))
    out.append(f"{label}: mean {r.mean()*100:+.2f}%, median {r.median()*100:+.2f}%, up {up}/26; all {n}-session windows "
               f"{b.mean()*100:+.2f}%, up {(b > 0).mean():.0%}; t {tt:.2f}; binomial p {binom_p(up, 26, (b > 0).mean()):.2f}; "
               f"2000-2012 mean {r.loc[:2012].mean()*100:+.2f}% up {(r.loc[:2012] > 0).sum()}/13; "
               f"2013-2025 mean {r.loc[2013:].mean()*100:+.2f}% up {(r.loc[2013:] > 0).sum()}/13")
k = int((t.exp_to_ye > 0.0164).sum())
out.append(f"Expiration close to Dec 31 above +1.64% (SPY 739/740 breakeven 739.28 from 727.32): {k}/26; "
           f"all 8-session windows {(windows(8) > 0.0164).mean():.0%}")
out.append("By year (%):\n" + (t[["exp_to_xmas", "exp_to_ye", "santa"]] * 100).round(2).to_string())
print("\n".join(out))
