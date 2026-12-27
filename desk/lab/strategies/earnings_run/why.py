"""Where the money of E1 came from: the reports, or a market that rose in those weeks? Looked at after the result.

    python3 desk/lab/strategies/earnings_run/why.py

closes.csv.gz: Robinhood daily closes, not adjusted. The NFLX split of 2025-11-17 is taken out below.
"""
import os
import numpy as np
import pandas as pd
import earnings_run as E

T = pd.concat([pd.read_csv(os.path.join(E.HERE, f"prices_{y}.csv")) for y in (2025, 2026)], ignore_index=True)
px = pd.read_csv(os.path.join(E.HERE, "closes.csv.gz"), index_col=0)
r = px.pct_change(); r = r.where(r.abs() < .45)
cum, ix = (1 + r.fillna(0)).cumprod(), {d: i for i, d in enumerate(px.index)}


def ret(s, a, b):
    return 100 * (cum[s].iloc[b] / cum[s].iloc[a] - 1)


T["st"] = [ret(x.symbol, ix[x.day10], ix[x.before]) for x in T.itertuples()]
T["spy"] = [ret("SPY", ix[x.day10], ix[x.before]) for x in T.itertuples()]
rows = []                                       # the same stocks, every other 10-session window
for s, g in T.groupby("symbol"):
    after, pre = [ix[d] for d in g.after], [(ix[a], ix[b]) for a, b in zip(g.day10, g.before)]
    for a in range(ix["2024-12-31"], len(px) - 10):
        b = a + 10
        if not (any(a < k <= b for k in after) or any(a < q and b > p for p, q in pre)):
            rows.append((s, ret(s, a, b), ret("SPY", a, b)))
O = pd.DataFrame(rows, columns=["symbol", "st", "spy"])
week = pd.to_datetime(T.before).dt.strftime("%G-%V")
m = O.groupby("symbol")[["st", "spy"]].mean()
print(f"ten sessions before a report: stock {T.st.mean():+.2f}%, SPY {T.spy.mean():+.2f}%  (n {len(T)})")
print(f"other ten-session windows:    stock {m.st.mean():+.2f}%, SPY {m.spy.mean():+.2f}%  (n {len(O)}, overlapping)")
d, e = T.st - T.symbol.map(m.st), (T.st - T.spy) - T.symbol.map(m.st - m.spy)
print(f"before a report minus other times: {d.mean():+.2f}% (t {E.tstat(d, week):.2f}), after taking SPY out {e.mean():+.2f}% (t {E.tstat(e, week):.2f})")
C, _ = E.clean(T)
x = 55 * E.variants(C, 1)["E1"][2]
q = pd.to_datetime(C.before).dt.to_period("Q").astype(str)
print("E1 by quarter:", x.groupby(q).mean().round(1).to_dict())
w = x.groupby(week).sum().sort_values()
print(f"{x.notna().sum()} trades in {week[x.notna()].nunique()} weeks, the best five weeks made {w.tail(5).sum():.0f} of {x.sum():.0f} dollars")
print(f"calls at 0.59 or less on day 10: {(C.call_day10 <= .59).sum()} of {C.call_day10.notna().sum()}, middle price {C.call_day10.median():.2f}")
print("biggest:", C.assign(e1=x.round(0)).dropna(subset=["e1"]).nlargest(5, "e1")[["symbol", "report", "call_day10", "call_before", "e1"]].values.tolist())

# do the left-out reports change the answer?
kept = x.notna()
print(f"stock move before the report: kept {T.st[kept].mean():+.2f}% (n {kept.sum()}), left out {T.st[~kept].mean():+.2f}% (n {(~kept).sum()})")
F = C.copy()                                    # a dropped sale price is replaced by what the other option says it was worth
for i in F.index[F.call_day10.notna() & F.call_before.isna()]:
    o = T.loc[i]
    F.loc[i, ["call_before", "put_before"]] = [max(o.put_before + o.stock_before - o.strike, .01), o.put_before]
y = 55 * E.variants(F, 1)["E1"][2]
print(f"with {y.notna().sum() - kept.sum()} dropped sales filled in: n {y.notna().sum()}, average {y.mean():+.2f}, t {E.tstat(y, week):.2f}")
