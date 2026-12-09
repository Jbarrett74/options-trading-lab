"""Study (2026-12-09 daily run): the bullish mirror of the rule-shape trade.

Candidate today: SPY 738/739 call debit spread exp 2026-12-18, entered 12/9 about 10:08am ET with SPY 726.73,
conservative debit 0.40 + $0.08 fees (max loss $40.08). Long strike 1.55% above spot, 7 sessions to expiry.

Method (no option model), same as the put studies:
- Every trading day since 2000, entry at the first 1-minute bar at or after 10:07am ET (S0).
- Exit at the close 7 sessions later. Strikes scaled: K_lo = S0 x 738/726.73, K_hi = S0 x 739/726.73.
- Payoff = clip(S_T - K_lo, 0, K_hi - K_lo) / (K_hi - K_lo). P&L = (payoff - 0.40) x 100 - 0.08.
- Filters: trend up (prior close above SMA20 and SMA50), trend down, mixed; and today's actual state
  (below both SMAs but within 1% of SMA20).
- Daily entries overlap 7 deep, so the t-stat divides n by 7. 2000-2017 and 2018+ shown separately.
Caveat: a fixed 0.40 debit ignores that call prices vary with implied vol. Holding to expiry differs from the real exit rule.

Run: python3 -I backtests/spy_1min/study_call_spread_mirror.py <candles_1m.csv.gz> <out.md>
"""
import csv, gzip, math, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
S_TODAY, K1, K2, DEBIT, FEES, HOLD = 726.73, 738.0, 739.0, 0.40, 0.08, 7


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
    return n, sum(1 for x in p if x > 0) / n, m, (m / (sd / math.sqrt(n / HOLD)) if sd else 0.0)


def main():
    ds, D = load(sys.argv[1])
    closes = [x["c"] for x in D]
    r1, r2 = K1 / S_TODAY, K2 / S_TODAY
    rows = []
    for i in range(50, len(ds) - HOLD):
        if D[i]["e"] is None:
            continue
        S0, ST = D[i]["e"], closes[i + HOLD]
        a, b = S0 * r1, S0 * r2
        pay = min(max(ST - a, 0.0), b - a) / (b - a)
        prev = closes[i - 1]
        s20 = sum(closes[i - 20:i]) / 20; s50 = sum(closes[i - 50:i]) / 50
        up, down = prev > s20 and prev > s50, prev < s20 and prev < s50
        near = down and prev / s20 - 1 > -0.01
        rows.append(dict(d=ds[i], pnl=(pay - DEBIT) * 100 - FEES, up=up, down=down, near=near))

    def line(label, sel):
        out = []
        for f in (lambda r: True, lambda r: r["d"].year < 2018, lambda r: r["d"].year >= 2018):
            s = stats([r["pnl"] for r in rows if sel(r) and f(r)])
            out.append(f"{s[0]} / {s[1]*100:.0f}% / {s[2]:+.2f} / {s[3]:+.2f}" if s else "- / - / - / -")
        return f"| {label} | " + " | ".join(out) + " |"

    L = ["# Bullish mirror: SPY 1-wide call spread 1.55% OTM at a fixed 0.40, 7-session hold (2026-12-09)", "",
         f"Daily 10:07am ET entries {rows[0]['d']} to {rows[-1]['d']}. Strikes scaled to spot. Held to expiry.", "",
         "Each cell: entries / win rate / average P&L in $ per spread / t-stat with n divided by 7.", "",
         "| Filter | All years | 2000-2017 | 2018+ |", "|---|---|---|---|",
         line("No filter", lambda r: True),
         line("Trend up (above SMA20 and SMA50)", lambda r: r["up"]),
         line("Mixed (between the averages)", lambda r: not r["up"] and not r["down"]),
         line("Trend down", lambda r: r["down"]),
         line("Like today (below both, within 1% of SMA20)", lambda r: r["near"]),
         "", "Break-even win rate is about 40% (risk $40.08 to make $59.92). An edge needs a positive average with t above 2 in both periods.",
         "Caveat: fixed debit, no option model, held to expiry."]
    open(sys.argv[2], "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
