"""Does SPY come back to its morning balance price? Plan: desk/specs/morning_balance_2026-12-27.md.

    python3 desk/lab/strategies/morning_balance/run.py          prints the table, writes result.csv and days.csv.gz beside this file
"""
import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
NAMES = {"E1": "Today's open", "E2": "Yesterday's close", "E3": "Middle of yesterday's range", "E4": "Average price paid today",
         "E5": "Middle of today's range", "E6": "Middle of the pre-market range"}
PERIODS = {"design": (2005, 2017), "validation": (2018, 2022), "holdout": (2023, 2026)}


def load(path=os.path.join(ROOT, "backtests/spy_1min/data/candles_1m.csv.gz")):
    d = pd.read_csv(path)
    d = d.drop_duplicates("timestamp").sort_values("timestamp")
    d = d[d.timestamp >= "2004-12-01"]
    d["day"] = d.timestamp.str[:10]
    d["m"] = d.timestamp.str[11:13].astype(int) * 60 + d.timestamp.str[14:16].astype(int)
    return d


def days(d):
    """One row per day that counts: P, the six levels, and the first touch flags."""
    reg = d[(d.m >= 570) & (d.m <= 959)]
    pre = d[(d.m >= 480) & (d.m <= 569)]
    prem = {k: ((g.close.max() + g.close.min()) / 2) for k, g in pre.groupby("day") if len(g) >= 30}
    out, last = [], None
    for day, g in reg.groupby("day", sort=True):
        m = g.m.values
        if len(g) < 380 or m[0] != 570 or m[-1] != 959:
            continue
        o, h, l, c, v = (g[k].values.astype(float) for k in ("open", "high", "low", "close", "volume"))
        am = m <= 609
        now = dict(day=day, close=c[-1], high=h.max(), low=l.min())
        if last and (pd.Timestamp(day) - pd.Timestamp(last["day"])).days <= 5 and (m == 609).any():
            P = c[m == 609][0]
            pm = ~am
            lv = dict(E1=o[0], E2=last["close"], E3=(last["high"] + last["low"]) / 2,
                      E4=((h + l + c)[am] / 3 * v[am]).sum() / v[am].sum(), E5=(h[am].max() + l[am].min()) / 2, E6=prem.get(day))
            for k, L in lv.items():
                if L is None or abs(P - L) / P < 0.0005:
                    continue
                M = 2 * P - L
                hit, mir = (l[pm] <= L) & (h[pm] >= L), (l[pm] <= M) & (h[pm] >= M)
                end = L if hit.any() else c[-1]
                out.append(dict(day=day, level=k, P=P, L=L, hit=bool(hit.any()), mirror=bool(mir.any()), close=c[-1],
                                move=(end / P - 1) * 100 * np.sign(L - P)))
        last = now
    return pd.DataFrame(out)


def table(x):
    rows = []
    y = x.day.str[:4].astype(int)
    for k in NAMES:
        for p, (a, b) in PERIODS.items():
            s = x[(x.level == k) & (y >= a) & (y <= b)]
            diff = s.hit.astype(float) - s.mirror.astype(float)
            t = lambda z: z.mean() / (z.std(ddof=1) / len(z) ** .5)  # noqa: E731
            rows.append(dict(level=k, name=NAMES[k], period=p, days=len(s), touched_pct=100 * s.hit.mean(), mirror_pct=100 * s.mirror.mean(),
                             diff_points=100 * diff.mean(), t=t(diff), avg_move_pct=s.move.mean(), avg_move_t=t(s.move)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    x = days(load())
    x = x[x.day >= "2005"]  # December 2004 is only there to give the first day a day before it
    t = table(x)
    t.round(4).to_csv(os.path.join(HERE, "result.csv"), index=False)
    x.round(5).to_csv(os.path.join(HERE, "days.csv.gz"), index=False)
    print("days that count:", x.groupby(x.day.str[:4].astype(int).map(lambda y: next(p for p, (a, b) in PERIODS.items() if a <= y <= b))).day.nunique().to_dict())
    print(t.round(3).to_string(index=False))
