"""Study (2026-12-08 daily run): does an FOMC or CPI release inside the holding window help or hurt
the real-rule style SPY put debit spread?

Why: real_rules.md blocks any trade with a major event before expiry. Every 7+ day expiry this week
has FOMC (12/9) and CPI (12/10) inside it. This checks whether event windows have actually paid a
1-point-wide put spread about 1.5% out of the money differently from quiet windows.

Method (no option model):
- Every trading day, entry at the first 1-minute bar at or after 10:07am ET (S0).
- Exit at the close 8 sessions later (about 10 calendar days, like a 12/8 entry to 12/18 expiry).
- Strikes scaled to S0 the same way as today's candidate: K_hi = S0 x 712/722.92, K_lo = S0 x 711/722.92.
- Payoff = clip(K_hi - S_T, 0, K_hi - K_lo) / (K_hi - K_lo). P&L = (payoff - 0.37) x 100 - 0.08 at today's
  conservative price 0.37.
- Event window: an FOMC decision day or CPI release day after the entry day and on or before the exit day
  (data/reference/events_calendar.json). Only entries from the first calendar event onward are used.
- Trend down: prior close below its 20- and 50-day SMA.
- Daily entries overlap 8 sessions deep, so the t-stat divides n by 8.
Caveat: a fixed 0.37 debit ignores that puts cost more before events (higher implied vol). That makes
event windows look better than they would have been at real prices.

Run: python3 -I backtests/spy_1min/study_event_window_put_spread.py <candles_1m.csv.gz> <events_calendar.json> <out.md>
"""
import csv, gzip, json, math, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
S_TODAY, K_HI, K_LO, DEBIT, FEES, HOLD = 722.92, 712.0, 711.0, 0.37, 0.08, 8
ENTRY_MIN = 10 * 60 + 7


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
            if x["e"] is None and m >= ENTRY_MIN:
                x["e"] = float(o)
    ds = sorted(days)
    return ds, [days[d] for d in ds]


def stats(p):
    n = len(p)
    if n < 2:
        return n, float("nan"), float("nan"), float("nan"), float("nan")
    m = sum(p) / n
    sd = (sum((x - m) ** 2 for x in p) / (n - 1)) ** 0.5
    t = m / (sd / math.sqrt(n / HOLD)) if sd else 0.0
    return n, sum(1 for x in p if x > 0) / n, m, t, sum(1 for x in p if x >= 100 - DEBIT * 100 - FEES - 1e-9) / n


def main():
    ds, D = load(sys.argv[1])
    ev = json.load(open(sys.argv[2]))
    fomc = {datetime.strptime(d, "%Y-%m-%d").date() for d in ev["fomc"]}
    cpi = {datetime.strptime(d, "%Y-%m-%d").date() for d in ev["cpi"]}
    first = min(min(fomc), min(cpi))
    closes = [x["c"] for x in D]
    hi_r, lo_r = K_HI / S_TODAY, K_LO / S_TODAY
    rows = []
    for i in range(50, len(ds) - HOLD):
        d = ds[i]
        if d < first or D[i]["e"] is None:
            continue
        x = ds[i + HOLD]
        S0, ST = D[i]["e"], closes[i + HOLD]
        kh, kl = S0 * hi_r, S0 * lo_r
        pay = min(max(kh - ST, 0.0), kh - kl) / (kh - kl)
        win = [e for e in fomc | cpi if d < e <= x]
        f = any(d < e <= x for e in fomc); c = any(d < e <= x for e in cpi)
        prev = closes[i - 1]
        down = prev < sum(closes[i - 20:i]) / 20 and prev < sum(closes[i - 50:i]) / 50
        rows.append(dict(d=d, pnl=(pay - DEBIT) * 100 - FEES, f=f, c=c, both=f and c, any=bool(win), down=down,
                         absmove=abs(ST / S0 - 1)))

    def line(label, sel):
        sub = [r for r in rows if sel(r)]
        n, w, m, t, full = stats([r["pnl"] for r in sub])
        mv = sum(r["absmove"] for r in sub) / len(sub) * 100 if sub else float("nan")
        return f"| {label} | {n} | {w*100:.0f}% | {full*100:.0f}% | {m:+.2f} | {t:+.2f} | {mv:.2f}% |" if n >= 2 else f"| {label} | {n} | - | - | - | - | - |"

    L = [f"# Event inside the window vs not, SPY 1-wide put spread 1.5% OTM, 8-session hold (2026-12-08)", "",
         f"Entries every trading day at 10:07am ET from {rows[0]['d']} to {rows[-1]['d']} (first calendar event {first}). "
         f"Debit fixed at today's conservative 0.37 + $0.08 fees. Strikes scaled to spot.", "",
         "| Filter | Entries | Win rate | Full payoff | Avg P&L $ | t (n/8) | Avg abs move |", "|---|---|---|---|---|---|---|",
         line("All", lambda r: True),
         line("No FOMC or CPI in window", lambda r: not r["any"]),
         line("FOMC in window", lambda r: r["f"]),
         line("CPI in window", lambda r: r["c"]),
         line("FOMC and CPI both in window", lambda r: r["both"]),
         line("Trend down, no event", lambda r: r["down"] and not r["any"]),
         line("Trend down, FOMC and CPI both", lambda r: r["down"] and r["both"]),
         "",
         "Break-even win rate is about 37% (risk $37.08 to make $62.92). An edge needs a positive average with t above 2.",
         "Caveat: event windows normally carry higher implied vol, so the real debit would have been above 0.37 there. "
         "Any advantage shown for event windows is an upper bound."]
    open(sys.argv[3], "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
