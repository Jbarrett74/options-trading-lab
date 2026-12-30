"""desk/specs/odds_clock2_2026-12-30.md: which 40 call and put pairs to pull.  python3 pick2.py SAVED_DAILY_BARS.txt"""
import json, sys
import pandas as pd
NAMES = "AAPL MSFT AMZN META GOOGL TSLA AMD JPM BAC DIS KO PFE XOM F INTC UBER NKE C WFC PYPL".split()
E = {2023: ["2023-03-17", "2023-06-16", "2023-09-15", "2023-12-15"], 2024: ["2024-03-15", "2024-06-21", "2024-09-20", "2024-12-20"]}
t = open(sys.argv[1]).read(); d = json.JSONDecoder().raw_decode(t[t.index('{"data"'):])[0]["data"]["results"]
px = {x["symbol"]: pd.Series({b["begins_at"][:10]: float(b["close_price"]) for b in x["bars"]}) for x in d}
print("symbol,expiry,strike,next_strike,day,close")
for i, s in enumerate(NAMES):
    for e in (E[2023][i % 4], E[2024][(i + 2) % 4]):
        cut = str((pd.Timestamp(e) - pd.Timedelta(days=36)).date()); p = px[s][px[s].index <= cut]; c = p.iloc[-1]
        step = 5 if c >= 50 else 1; k = step * round(c / step); n = k + step if c > k else k - step
        print(f"{s},{e},{k},{n},{p.index[-1]},{c}")
