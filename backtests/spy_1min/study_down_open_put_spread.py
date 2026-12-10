"""Study (2026-12-10 daily run): today's setup. SPY opened lower after CPI (-0.96% at 10:07am ET vs the prior
close) with the trend down. Does a 1-wide put spread about 1.5% out of the money pay after a down open?

Candidate: SPY 707/706 put exp 2026-12-18 with SPY 717.80, conservative 0.42 + $0.08 fees (max loss $42.08), 6 sessions.

Method (no option model): every trading day since 2000, entry at the first bar at or after 10:07am ET (S0).
Gap = S0 / prior close - 1. Strikes scaled to S0 (707/717.80, 706/717.80). Exit at the close 6 sessions later.
Payoff = clip(K_hi - S_T, 0, 1 strike width) / width. P&L = (payoff - 0.42) x 100 - 0.08. t-stat divides n by 6.
Filters: gap <= -0.75%, trend down (prior close below SMA20 and SMA50), CPI release days (2022+).
Caveat: fixed debit; after a down open puts are pricier, so real costs on those days were higher than 0.42 in calm years.

Run: python3 -I backtests/spy_1min/study_down_open_put_spread.py <candles_1m.csv.gz> <events_calendar.json> <out.md>
"""
import csv, gzip, json, math, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
S_TODAY, K_HI, K_LO, DEBIT, FEES, HOLD = 717.80, 707.0, 706.0, 0.42, 0.08, 6


def load(path):
    days = {}
    with gzip.open(path, "rt") as f:
        r = csv.reader(f); next(r)
        for ts, o, h, l, c, v in r:
            t = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(ET)
            m = t.hour * 60 + t.minute
            if m < 570 or m >= 960:
                continue
            x = days.setdefault(t.date(), {"c": None, "e": None})
            x["c"] = float(c)
            if x["e"] is None and m >= 607:
                x["e"] = float(o)
    ds = sorted(days)
    return ds, [days[d] for d in ds]


def stats(p):
    n = len(p)
    if n < 2:
        return None
    m = sum(p) / n
    sd = (sum((x - m) ** 2 for x in p) / (n - 1)) ** 0.5
    return n, sum(1 for x in p if x > 0) / n, m, (m / (sd / math.sqrt(max(n / HOLD, 1))) if sd else 0.0)


def main():
    ds, D = load(sys.argv[1])
    cpi = {datetime.strptime(d, "%Y-%m-%d").date() for d in json.load(open(sys.argv[2]))["cpi"]}
    closes = [x["c"] for x in D]
    hr, lr = K_HI / S_TODAY, K_LO / S_TODAY
    rows = []
    for i in range(50, len(ds) - HOLD):
        if D[i]["e"] is None:
            continue
        S0, ST, prev = D[i]["e"], closes[i + HOLD], closes[i - 1]
        kh, kl = S0 * hr, S0 * lr
        pay = min(max(kh - ST, 0.0), kh - kl) / (kh - kl)
        down = prev < sum(closes[i - 20:i]) / 20 and prev < sum(closes[i - 50:i]) / 50
        rows.append(dict(d=ds[i], pnl=(pay - DEBIT) * 100 - FEES, gap=S0 / prev - 1, down=down, cpi=ds[i] in cpi))

    def line(label, sel):
        out = []
        for f in (lambda r: True, lambda r: r["d"].year < 2018, lambda r: r["d"].year >= 2018):
            s = stats([r["pnl"] for r in rows if sel(r) and f(r)])
            out.append(f"{s[0]} / {s[1]*100:.0f}% / {s[2]:+.2f} / {s[3]:+.2f}" if s else "- / - / - / -")
        return f"| {label} | " + " | ".join(out) + " |"

    L = ["# Down open, trend down: SPY 1-wide put spread 1.5% OTM at a fixed 0.42, 6-session hold (2026-12-10)", "",
         f"Daily 10:07am ET entries {rows[0]['d']} to {rows[-1]['d']}. Gap = 10:07am price vs prior close.", "",
         "Each cell: entries / win rate / average P&L in $ per spread / t-stat with n divided by 6.", "",
         "| Filter | All years | 2000-2017 | 2018+ |", "|---|---|---|---|",
         line("No filter", lambda r: True),
         line("Gap <= -0.75%", lambda r: r["gap"] <= -0.0075),
         line("Trend down", lambda r: r["down"]),
         line("Gap <= -0.75% and trend down (today)", lambda r: r["gap"] <= -0.0075 and r["down"]),
         line("CPI day, gap <= -0.5%", lambda r: r["cpi"] and r["gap"] <= -0.005),
         line("CPI day, any gap", lambda r: r["cpi"]),
         "", "Break-even win rate is about 42% (risk $42.08 to make $57.92). An edge needs a positive average with t above 2 in both periods.",
         "Caveat: fixed debit and no option model; down-open days usually carry higher implied vol, so real debits were higher."]
    open(sys.argv[3], "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
