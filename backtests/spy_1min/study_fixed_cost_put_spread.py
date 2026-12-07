"""Study (2026-12-07 daily run): would today's candidate have paid, priced at today's real quote?

Candidate: SPY 712/711 put debit spread, exp 2026-12-18, entered Monday 12/7 about 10:07am ET with SPY 724.02.
Real conservative debit 0.36 (pay ask 7.13, receive bid 6.77) plus $0.08 fees, so max loss $36.08.
Short strike sits 1.66% below spot, width 1 point (0.138% of spot). Breakeven needs SPY below 711.64 at expiry.

Method (no option model, so no IV assumption):
- Every Monday in the 1-minute SPY history, take the 10:07am ET price as entry S0.
- Scale the strikes to S0 (K_hi = S0 x 712/724.02, K_lo = S0 x 711/724.02).
- Hold to the close of the Friday of the following week (9 sessions later when both weeks are full).
- Payoff at expiry = clip(K_hi - S_T, 0, K_hi - K_lo) / (K_hi - K_lo), in units of the 1-point width.
- P&L per spread = (payoff - 0.36) x 100 - 0.08. Win needs payoff > 0.3608.
- Filters: trend down (prior close below its 20- and 50-day SMA, as in the user's trend check), RV20 bucket like today's,
  and post-CPI weeks (2022+, events calendar). Overseas and gamma history are not in this data, so those checks are not tested.
- The real rule closes by 1:15pm the day before expiry and has a 2x take-profit. Those need option prices, so this study
  holds to expiry. That is a simplification.
- Consecutive Mondays overlap by one week, so the effective sample is about half the trade count.

Run: python3 -I backtests/spy_1min/study_fixed_cost_put_spread.py <candles_1m.csv.gz> <events_calendar.json> <out.md>
"""
import csv, gzip, json, math, sys
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
S_TODAY, K_HI, K_LO, DEBIT, FEES = 724.02, 712.0, 711.0, 0.36, 0.08
ENTRY_MIN = 10 * 60 + 7


def load(path):
    days = {}
    with gzip.open(path, "rt") as f:
        r = csv.reader(f)
        next(r)
        for ts, o, h, l, c, v in r:
            t = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(ET)
            m = t.hour * 60 + t.minute
            if m < 570 or m >= 960:
                continue
            d = t.date()
            x = days.setdefault(d, {"c": None, "e": None})
            x["c"] = float(c)
            if x["e"] is None and m >= ENTRY_MIN:
                x["e"] = float(o)
    ds = sorted(days)
    return ds, [days[d] for d in ds]


def rv20(closes, i):
    r = [math.log(closes[j] / closes[j - 1]) for j in range(i - 20, i)]
    return (sum(a * a for a in r) / 20) ** 0.5 * math.sqrt(252)


def stats(pnls):
    n = len(pnls)
    if n < 2:
        return n, float("nan"), float("nan"), float("nan")
    mean = sum(pnls) / n
    sd = (sum((p - mean) ** 2 for p in pnls) / (n - 1)) ** 0.5
    t_eff = mean / (sd / math.sqrt(n / 2)) if sd else 0.0  # halve n for the one-week overlap
    win = sum(1 for p in pnls if p > 0) / n
    return n, win, mean, t_eff


def main():
    ds, D = load(sys.argv[1])
    ev = json.load(open(sys.argv[2]))
    cpi = sorted(datetime.strptime(d, "%Y-%m-%d").date() for d in ev["cpi"])
    closes = [x["c"] for x in D]
    idx = {d: i for i, d in enumerate(ds)}
    hi_r, lo_r = K_HI / S_TODAY, K_LO / S_TODAY
    today_rv = None
    rows = []
    for i in range(50, len(ds)):
        d = ds[i]
        if d.weekday() != 0 or D[i]["e"] is None:
            continue
        exp = d + timedelta(days=11)
        if exp not in idx:  # skip holiday weeks where the Friday is missing
            continue
        S0, ST = D[i]["e"], closes[idx[exp]]
        kh, kl = S0 * hi_r, S0 * lo_r
        payoff = min(max(kh - ST, 0.0), kh - kl) / (kh - kl)
        pnl = (payoff - DEBIT) * 100 - FEES
        prev = closes[i - 1]
        s20 = sum(closes[i - 20:i]) / 20
        s50 = sum(closes[i - 50:i]) / 50
        down = prev < s20 and prev < s50
        rv = rv20(closes, i)
        post_cpi = any(d - timedelta(days=7) < c < d for c in cpi)
        rows.append(dict(d=d, pnl=pnl, down=down, rv=rv, post_cpi=post_cpi, move=ST / S0 - 1))
    # today's RV20 from the Robinhood daily closes used in the 12/7 trend check (last 21 closes, 11/5 to 12/4)
    rh = [733.00, 735.29, 752.69, 749.92, 759.81, 757.12, 754.37, 739.95, 732.44, 730.20, 715.87, 689.81,
          722.29, 718.78, 716.70, 728.32, 732.92, 739.05, 738.86, 739.18, 728.08]
    today_rv = rv20(rh, 21)
    lo_b, hi_b = today_rv * 0.75, today_rv * 1.25

    def line(label, sel):
        out = []
        for per, f in (("all", lambda r: True), ("2000-2017", lambda r: r["d"].year < 2018), ("2018+", lambda r: r["d"].year >= 2018)):
            n, w, m, t = stats([r["pnl"] for r in rows if sel(r) and f(r)])
            out.append(f"{n} / {w*100:.0f}% / {m:+.2f} / {t:+.2f}" if n >= 2 else f"{n} / - / - / -")
        return f"| {label} | " + " | ".join(out) + " |"

    L = ["# Today's real-priced SPY 712/711 put spread, replayed on every Monday since 2000 (2026-12-07)", "",
         f"Data {ds[0]} to {ds[-1]}. Debit fixed at today's real conservative price, 0.36 + $0.08 fees, strikes scaled to spot. "
         f"Hold to the Friday of the next week. Today's RV20 (SPY daily closes) is {today_rv*100:.1f}%. "
         f"RV bucket = Mondays with RV20 between {lo_b*100:.1f}% and {hi_b*100:.1f}%.", "",
         "Each cell: trades / win rate / average P&L in $ per spread / t-stat with n halved for overlap.", "",
         "| Filter | All years | 2000-2017 | 2018+ |", "|---|---|---|---|",
         line("No filter", lambda r: True),
         line("Trend down (below SMA20 and SMA50)", lambda r: r["down"]),
         line("RV bucket like today", lambda r: lo_b <= r["rv"] <= hi_b),
         line("Trend down + RV bucket", lambda r: r["down"] and lo_b <= r["rv"] <= hi_b),
         line("Post-CPI Monday (2022+)", lambda r: r["post_cpi"]),
         line("Post-CPI + trend down (2022+)", lambda r: r["post_cpi"] and r["down"]),
         "",
         "Break-even win rate is about 36% (risk $36.08 to make $63.92). A positive average with t above 2 in both periods would be "
         "evidence of an edge. Anything else is not.",
         "",
         "Caveats: the 0.36 price reflects today's implied vol. In calm years the same strikes would have cost less, so the "
         "no-filter and trend rows overstate the cost in low-vol periods and the RV bucket row is the fairer comparison. "
         "Holding to expiry differs from the real exit rule. Overseas and gamma checks are not in the data."]
    open(sys.argv[3], "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
