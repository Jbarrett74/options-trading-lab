"""Study: cheap short-dated SPY options bought Monday open, sold by Wednesday 1:15pm ET.

Uses 26 years of SPY 1-minute candles (backtests/spy_1min/data/candles_1m.csv.gz, see fetch_data.sh)
and the event calendar in data/reference/events_calendar.json.

Option prices are MODELED with Black-Scholes. Implied vol is an assumption:
IV = ratio x 20-day realized vol (ratios 0.45 / 0.55 / 0.70 for calls, 0.80 / 0.95 / 1.10 for puts,
bracketing what we saw on 11/27: SPY 755C IV 16-20% and 690P IV 30% with realized vol 32%).
IV is held fixed through the trade. Fills pay a half-spread of 0.02 each way plus $0.04 fees per side.
No real option prices are used, so results show sensitivity, not a proven edge.

Run: python3 -I backtests/spy_1min/study_long_otm.py <candles_1m.csv.gz> <events_calendar.json> <out.md>
"""
import csv, gzip, json, math, sys
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
SQ2 = math.sqrt(2.0)


def ncdf(x):
    return 0.5 * (1 + math.erf(x / SQ2))


def bs(S, K, T, iv, call=True):
    if T <= 0:
        return max(S - K, 0.0) if call else max(K - S, 0.0)
    v = iv * math.sqrt(T)
    d1 = (math.log(S / K) + 0.5 * v * v) / v
    d2 = d1 - v
    if call:
        return S * ncdf(d1) - K * ncdf(d2)
    return K * ncdf(-d2) - S * ncdf(-d1)


def delta(S, K, T, iv, call=True):
    v = iv * math.sqrt(T)
    d1 = (math.log(S / K) + 0.5 * v * v) / v
    return ncdf(d1) if call else ncdf(d1) - 1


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
            o, h, l, c = float(o), float(h), float(l), float(c)
            x = days.get(d)
            if x is None:
                x = days[d] = {"o": o, "h": h, "l": l, "c": c, "h1315": h if m < 795 else None,
                               "l1315": l if m < 795 else None, "p1315": c if m < 795 else None}
            else:
                x["h"] = max(x["h"], h); x["l"] = min(x["l"], l); x["c"] = c
                if m < 795:
                    x["h1315"] = h if x["h1315"] is None else max(x["h1315"], h)
                    x["l1315"] = l if x["l1315"] is None else min(x["l1315"], l)
                    x["p1315"] = c
    ds = sorted(days)
    return ds, [days[d] for d in ds]


def strike_for_delta(S, T, iv, target, call):
    lo, hi = (S, S * 1.5) if call else (S * 0.5, S)
    for _ in range(60):
        K = (lo + hi) / 2
        dl = abs(delta(S, K, T, iv, call))
        if call:
            lo, hi = (K, hi) if dl > target else (lo, K)
        else:
            lo, hi = (lo, K) if dl > target else (K, hi)
    return round((lo + hi) / 2)


def run(ds, D, events, call, ratio, target_delta, tp_mult, skip_events, vol_filter):
    closes = [x["c"] for x in D]
    ev = set()
    for k in ("fomc", "cpi", "jobs"):
        ev |= set(events[k])
    res = []
    for i in range(21, len(ds) - 4):
        if ds[i].weekday() != 0:
            continue
        # need Mon, Tue, Wed consecutive sessions and a Friday expiry date
        if not (ds[i + 1] - ds[i] == timedelta(1) and ds[i + 2] - ds[i] == timedelta(2)):
            continue
        fri = ds[i] + timedelta(4)
        if skip_events and any(str(ds[i] + timedelta(j)) in ev for j in range(0, 5)):
            continue
        r = [math.log(closes[j] / closes[j - 1]) for j in range(i - 20, i)]
        rv = (sum(a * a for a in r) / 20) ** 0.5 * math.sqrt(252)
        if vol_filter and rv <= vol_filter:
            continue
        iv = max(0.08, ratio * rv)
        S0 = D[i]["o"]
        T0 = (4 + 6.5 / 24) / 365  # Monday 9:30 to Friday 4pm, calendar time
        K = strike_for_delta(S0, T0, iv, target_delta, call)
        prem = bs(S0, K, T0, iv, call) + 0.02
        if prem < 0.05:
            continue
        cost = prem * 100 + 0.04
        exit_val = None
        # check take-profit at each day's extreme (Mon, Tue full day; Wed until 1:15pm)
        for j, (key, hours_left) in enumerate(((None, 0), (None, 0), ("1315", 0))):
            x = D[i + j]
            ext = (x["h"] if call else x["l"]) if j < 2 else (x["h1315"] if call else x["l1315"])
            if ext is None:
                continue
            T = (4 - j + (6.5 / 24 if j < 2 else 2.75 / 24)) / 365  # value at end of that window, conservative
            val = bs(ext, K, T, iv, call) - 0.02
            if tp_mult and val >= tp_mult * prem:
                exit_val = tp_mult * prem
                break
        if exit_val is None:
            p = D[i + 2]["p1315"] or D[i + 2]["c"]
            T = (2 + 2.75 / 24) / 365
            exit_val = max(bs(p, K, T, iv, call) - 0.02, 0.0)
        pnl = exit_val * 100 - 0.04 - cost
        res.append((ds[i], rv, K, prem, pnl, pnl / cost))
    return res


def summarize(res):
    n = len(res)
    if n == 0:
        return None
    rr = [x[5] for x in res]
    wins = sum(1 for x in rr if x > 0)
    mean = sum(rr) / n
    sd = (sum((x - mean) ** 2 for x in rr) / (n - 1)) ** 0.5 if n > 1 else 0
    t = mean / (sd / math.sqrt(n)) if sd > 0 else 0
    split = [x for x in res if x[0].year >= 2018]
    oos = sum(x[5] for x in split) / len(split) if split else float("nan")
    return n, wins / n, mean, t, oos, len(split)


def main():
    ds, D = load(sys.argv[1])
    events = json.load(open(sys.argv[2]))
    lines = ["# Long cheap SPY options, Monday open to Wednesday 1:15pm (modeled prices)", "",
             f"Data: {ds[0]} to {ds[-1]}, {len(ds)} sessions. Return on risk = P&L / premium paid. "
             "'2018+' is the later period, shown separately as a rough out-of-sample check (nothing was fitted).", "",
             "| Side | IV ratio | Delta | Take profit | Skip event weeks | RV20 filter | Trades | Win % | Avg return on risk | t-stat | Avg 2018+ (n) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for call, ratios in ((True, (0.45, 0.55, 0.70)), (False, (0.80, 0.95, 1.10))):
        for ratio in ratios:
            for td in (0.06, 0.15):
                for tp in (None, 2.0):
                    for skip in (False, True):
                        for vf in (None, 0.25):
                            s = summarize(run(ds, D, events, call, ratio, td, tp, skip, vf))
                            if not s:
                                continue
                            n, wr, mean, t, oos, no = s
                            lines.append(f"| {'call' if call else 'put'} | {ratio} | {td} | {tp or 'none'} | {'yes' if skip else 'no'} | "
                                         f"{'>25%' if vf else 'any'} | {n} | {wr*100:.1f} | {mean*100:+.1f}% | {t:+.2f} | {oos*100:+.1f}% ({no}) |")
    lines += ["", "Event weeks: an FOMC, CPI or jobs-report date falls Monday to Friday of the trade week. "
              "Event dates only cover 2022 onward, so 'skip' has no effect before 2022."]
    open(sys.argv[3], "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
