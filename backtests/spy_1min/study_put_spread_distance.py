"""Study (2026-12-11 daily run): does a 1-wide SPY put debit spread closer to spot do better than the 1.5% OTM
version the rule shadows use? Answers the open question "test spreads closer to spot".

Live debits from Robinhood 12/11 10:10am ET, SPY 703.92, expiry 2026-12-18 (5 sessions). Conservative = buy ask,
sell bid; mid = mark difference. Fees $0.08 per spread on top. IV around 27-29% today (elevated).

  distance  spread    conservative  mid
  0.0%      704/703   0.51          0.42
  0.3%      702/701   0.54          0.40   (702 ask size 1, noisy)
  0.6%      700/699   0.49          0.37
  0.85%     698/697   0.48          0.355
  1.1%      696/695   0.46          0.29
  1.4%      694/693   0.43          0.295

Method (no option model): every trading day since 2000, entry at the first bar at or after 10:07am ET (S0).
Strikes scaled to S0 by the same ratio as today. Exit at the close 5 sessions later. Payoff = clip(K_hi - S_T, 0, w)/w.
P&L = (payoff - debit) x 100 - 0.08. t-stat divides n by 5 (overlapping holds).
Filters: trend down (prior close below SMA20 and SMA50); trend down and prior day fell 1% or more (today's setup).
Caveat: fixed debit. Today's elevated IV makes out-of-the-money spreads dearer than in calm years, so the far rows
are charged more than they usually were. Near-spot spreads cost close to 0.5 in any regime.

Run: python3 -I backtests/spy_1min/study_put_spread_distance.py <candles_1m.csv.gz> <out.md>
"""
import csv, gzip, math, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
S_TODAY, FEES, HOLD = 703.92, 0.08, 5
ROWS = [("0.0%", 704, 703, 0.51, 0.42), ("0.3%", 702, 701, 0.54, 0.40), ("0.6%", 700, 699, 0.49, 0.37),
        ("0.85%", 698, 697, 0.48, 0.355), ("1.1%", 696, 695, 0.46, 0.29), ("1.4%", 694, 693, 0.43, 0.295)]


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


def fmt(s):
    return f"{s[0]} / {s[1]*100:.0f}% / {s[2]:+.2f} / {s[3]:+.2f}" if s else "- / - / - / -"


def main():
    ds, D = load(sys.argv[1])
    closes = [x["c"] for x in D]
    base = []
    for i in range(50, len(ds) - HOLD):
        if D[i]["e"] is None:
            continue
        prev = closes[i - 1]
        down = prev < sum(closes[i - 20:i]) / 20 and prev < sum(closes[i - 50:i]) / 50
        base.append(dict(d=ds[i], S0=D[i]["e"], ST=closes[i + HOLD], down=down, drop=prev / closes[i - 2] - 1))
    filters = [("All days", lambda r: True), ("Trend down", lambda r: r["down"]),
               ("Trend down, prior day -1% or worse (today)", lambda r: r["down"] and r["drop"] <= -0.01)]
    L = [f"# SPY 1-wide put debit spread: distance from spot, 5-session hold, live 12/11 debits (2026-12-11)", "",
         f"Daily 10:07am ET entries {base[0]['d']} to {base[-1]['d']}. Each cell: entries / win rate / average P&L in $ per spread / t-stat (n divided by 5).", ""]
    for fname, sel in filters:
        L += [f"## {fname}", "", "| Distance | Spread | Debit | All years | 2000-2017 | 2018+ |", "|---|---|---|---|---|---|"]
        for lab, kh0, kl0, cons, mid in ROWS:
            for kind, debit in (("conservative", cons), ("mid", mid)):
                cells = []
                for per in (lambda r: True, lambda r: r["d"].year < 2018, lambda r: r["d"].year >= 2018):
                    p = []
                    for r in base:
                        if not (sel(r) and per(r)):
                            continue
                        kh, kl = r["S0"] * kh0 / S_TODAY, r["S0"] * kl0 / S_TODAY
                        pay = min(max(kh - r["ST"], 0.0), kh - kl) / (kh - kl)
                        p.append((pay - debit) * 100 - FEES)
                    cells.append(fmt(stats(p)))
                L.append(f"| {lab} | {kh0}/{kl0} | {debit:.3f} {kind} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["Break-even win rate equals the debit (about 43% to 54% at conservative fills, 29% to 42% at mid).",
          "An edge needs a positive average with t above 2 in both periods at conservative fills.",
          "Caveat: fixed debit, no option model, one day's quotes at elevated IV."]
    open(sys.argv[2], "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
