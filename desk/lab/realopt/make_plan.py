"""Harvest plan for engine v2: real expired-option daily closes for SPY, QQQ, IWM.
Expiries: standard monthly (third Friday; if not a trading day, the trading day before), 2018-01 to 2026-11.
Sample dates: 30, 15, 5 and 1 trading days before expiry.
Strike sets (strike = round(S * (1+m)) to $1, S = underlying close on the anchor date):
  L, anchored at T-30, fetched at T-30, T-15, T-5, T-1: puts m = -5%, -2%, 0 ; calls m = 0, +2%, +5%
  S, anchored at T-5,  fetched at T-5, T-1:            puts m = -2%, -1%, 0 ; calls m = 0, +1%, +2%
Output: plans/<TICKER>_<period>.csv  (one row per contract x sample date)."""
import pandas as pd, datetime as dt
D = "/home/user/options-trading-lab/desk/lab/data"
PERIODS = {"A": ("2018-01-01", "2020-12-31"), "B": ("2021-01-01", "2023-12-31"), "C": ("2024-01-01", "2026-11-30")}
L = [("put", -.05), ("put", -.02), ("put", 0), ("call", 0), ("call", .02), ("call", .05)]
S = [("put", -.02), ("put", -.01), ("put", 0), ("call", 0), ("call", .01), ("call", .02)]
for tk in ["SPY", "QQQ", "IWM"]:
    d = pd.read_csv(f"{D}/{tk.lower()}_daily.csv", parse_dates=["date"]).set_index("date").close
    days = list(d.index)
    rows = []
    for y in range(2018, 2027):
        for mo in range(1, 13):
            first = dt.date(y, mo, 1)
            fri = first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
            ex = pd.Timestamp(fri)
            if ex > pd.Timestamp("2026-11-30"):
                continue
            i = max(j for j, x in enumerate(days) if x <= ex)
            exp = days[i]
            for setname, grid, anchor_off, offs in (("L", L, 30, (30, 15, 5, 1)), ("S", S, 5, (5, 1))):
                s0 = d.iloc[i - anchor_off] if False else d[days[i - anchor_off]]
                for typ, m in grid:
                    k = int(round(s0 * (1 + m)))
                    for o in offs:
                        sd = days[i - o]
                        rows.append(dict(ticker=tk, expiry=exp.date(), set=setname, type=typ, m_anchor=m, strike=k,
                                         anchor_close=round(s0, 2), sample_date=sd.date(), td_before=o, spot=round(d[sd], 2)))
    p = pd.DataFrame(rows).drop_duplicates(["expiry", "type", "strike", "sample_date"])
    for per, (a, b) in PERIODS.items():
        q = p[(p.expiry.astype(str) >= a) & (p.expiry.astype(str) <= b)]
        q.to_csv(f"plans/{tk}_{per}.csv", index=False)
        print(tk, per, "expiries", q.expiry.nunique(), "contracts", len(q.drop_duplicates(["expiry", "type", "strike"])), "rows", len(q), "dates", q.sample_date.nunique())
