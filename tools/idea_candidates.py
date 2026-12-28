"""First half of the daily idea: which big, heavily traded stocks and funds have an option near the money for $60?
No broker calls.

    python3 tools/idea_candidates.py           which ones to pull prices for
    python3 tools/idea_candidates.py --rank    the best ten, with the option strikes to look up

The whole routine. Every "save" is python3 tools/archive_pulls.py, about ten seconds.
1. Call mcp__Robinhood_Trading__preview_scan with exactly what is in desk/idea_scan.json. It is read-only and saves nothing
   at Robinhood. The filters are wide on purpose: a long answer goes to a file and costs few tokens. Save. Run this file.
2. Make the get_equity_historicals call it prints. Save. Run this file with --rank.
3. Look up each printed strike with get_option_instruments (chain_symbol, expiration_dates, strike_price, type). Not every
   half-dollar strike exists. Never pull a whole expiry, that is 50 KB a stock. Leave out what asks over 0.59 or has a bid/ask gap over 10%.
4. For what is left: get_option_quotes and get_equity_quotes in the same turn, get_earnings_results for each stock (funds
   have none), get_equity_fundamentals for all of them (a dividend before expiry makes calls look cheap), and the five-year
   get_equity_historicals call that --rank printed. Save.
5. python3 tools/idea_odds.py --saved

It keeps stocks of $10 billion or more and the funds in FUNDS (tools/idea_odds.py) when they have at least 400,000 open
option contracts (below that nearly every bid/ask gap was over 10% on 2026-12-23), an at-the-money option worth about $150
or less, so that $60 buys one close to the price, no report from today to the last sale day, and no SKIP in the last five
ideas. Companies come before funds, because the user was tired of index funds (2026-12-23). Within each, the most open contracts
come first: a small bid/ask gap is the one thing sure to help, and in our saved quotes of 11 names the gap shrank with the
number of open contracts (rank correlation -0.68, a small sample).
Until 2026-12-27 a name also had to have moved at least as much lately as its options implied. That cut is gone, here and in the
scan: on 18 stocks and funds from 2011 to 2026 it did not find better buys (desk/results/closest_kinds.md, test 5). These cuts
only save work. The answer comes from tools/idea_odds.py, which still says SKIP when the last 20 or 60 sessions were calmer
than implied.
"""
import argparse, csv, gzip, json, math, os, sys
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pandas_market_calendars as mcal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idea_odds as I  # noqa: E402

LOG = os.path.join(I.ROOT, "desk", "ideas.csv")


def expiry(today):
    """The monthly expiry two to five weeks away, or else the weekly one nearest to 23 days."""
    week, days = {}, mcal.get_calendar("NYSE").schedule(start_date=today, end_date=today + timedelta(days=42)).index
    for d in days:
        week[d.isocalendar()[:2]] = d.date()                  # the last session of each week
    third = lambda d: (lambda f: f + timedelta(days=(4 - f.weekday()) % 7 + 14))(d.replace(day=1))
    ok = [d for d in week.values() if 14 <= (d - today).days <= 35]
    return min(ok, key=lambda d: (third(d).isocalendar()[:2] != d.isocalendar()[:2], abs((d - today).days - 23)))


def scan(now):
    pulls = I.saved("preview_scan", now)
    if not pulls:
        sys.exit("no scan saved today: call preview_scan with desk/idea_scan.json, then run tools/archive_pulls.py")
    out, res = [], pulls[-1][2]["result"]
    if res["total_items"] > len(res["results"]):              # Robinhood returns 200 at most, dearest first
        sys.exit(f"the scan was cut off at {len(res['results'])} of {res['total_items']} names and the cheapest are missing: "
                 "call it again with a higher option open interest, then run tools/archive_pulls.py")
    for x in res["results"]:
        num = lambda k: float(x["columns"].get(k) or "nan")   # funds have no size and no report date here
        n = num("Earnings date")
        out.append({"symbol": x["ticker"], "size": num("Market cap"), "price": num("Last"), "iv": num("Implied volatility"), "wild": min(num("RV20"), num("RV60")),
                    "open": num("Option open interest"), "report": None if math.isnan(n) else datetime.strptime(str(int(n)), "%Y%m%d").date()})
    return out


def keep(rows, today, e, last):
    skips, floor, root = set(), I.rules()["other_tickers"]["min_size"], math.sqrt((e - today).days / 365)
    if os.path.exists(LOG):
        with open(LOG, newline="") as f:
            skips = {r["symbol"] for r in list(csv.DictReader(f))[-5:] if r["told_user"] == "SKIP"}
    ok = [r for r in rows if (r["size"] >= floor or r["symbol"] in I.FUNDS) and r["open"] >= 4e5 and r["iv"] > 0
          and r["price"] >= 3 and 0.4 * r["price"] * r["iv"] * root <= 1.5       # about what an at-the-money option costs a share
          and r["symbol"] not in skips and not (r["report"] and today <= r["report"] <= last)]
    return sorted(ok, key=lambda r: (r["symbol"] in I.FUNDS, -r["open"]))


def strikes(kind, S, iv, T, most=0.55, least=0.15):
    """The strikes nearest the money that should cost $55 or less, on half-dollar and on whole-dollar steps."""
    out = set()
    for step in (0.5, 1.0):
        ks = [k * step for k in range(1, int(2 * S / step) + 1)]
        ks = [k for k in (ks if kind == "call" else ks[::-1]) if float(I.price(kind, S, k, T, iv)) <= most]
        if ks and float(I.price(kind, S, ks[0], T, iv)) >= least:
            out.add(ks[0])
    return " ".join(f"{k:g}" for k in sorted(out)) or "none"


def rank(rows, bars, reports, done):
    """The names with fresh prices, in the order given, with their usual moves against the implied ones for information."""
    out = []
    for r in rows:
        b = bars.get(r["symbol"])
        if b is None or len(b) < 61 or b.index[-1].date() < done:
            continue
        m, days = np.log(b["close"]).diff().values, [pd.Timestamp(d) for d in reports.get(r["symbol"], [])]
        if days:
            m = np.where(I.report_days(b, days), np.nan, m)
        r["v20"], r["v60"] = (float(I.usual_vol(m, n)[-1] * math.sqrt(252)) for n in (20, 60))
        r["ratio"] = min(r["v20"], r["v60"]) / r["iv"]
        out += [r] if math.isfinite(r["ratio"]) else []
    return out


def unpriced(best, now, e):
    """The names of the list for which no option quote for that expiry was saved today. The odds tool says nothing about them."""
    with gzip.open(os.path.join(I.ARCHIVE, "option_instruments.csv.gz"), "rt", newline="") as f:
        name = {r["id"]: r["symbol"] for r in csv.DictReader(f) if r["expiration_date"] == str(e)}
    have = {name.get(r["quote"]["instrument_id"]) for _, _, d in I.saved("get_option_quotes", now) for r in d["results"] if r.get("quote")}
    return [r["symbol"] for r in best if r["symbol"] not in have]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rank", action="store_true")
    ap.add_argument("--now")
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    today = now.astimezone(I.ET).date()
    e = expiry(today)
    last, every = I.sell_day(e), scan(now)
    rows = keep(every, today, e, last)
    pull = lambda names, start: json.dumps({"symbols": names, "start_time": str(start), "interval": "day", "adjustment_type": "split"})
    print(f"{len(every)} names in the scan, {len(rows)} kept. Expiry {e}, last sale day {last}.")
    if not a.rank:
        print("get_equity_historicals " + pull([r["symbol"] for r in rows[:35]], today - timedelta(days=105)))
        return 0
    past = mcal.get_calendar("NYSE").schedule(start_date=today - timedelta(days=12), end_date=today)["market_close"]
    done = max(t.to_pydatetime() for t in past if t.to_pydatetime() <= now).astimezone(I.ET).date()
    best = rank(rows, I.saved_bars(now), I.load_reports(), done)[:10]
    if not best:
        sys.exit("nothing left: today's daily prices are not saved yet")
    T = (datetime.fromisoformat(f"{e}T16:00:00").replace(tzinfo=I.ET) - now).total_seconds() / (365 * 86400)
    for k, r in enumerate(best, 1):
        print(f"{k}. {r['symbol']} ${r['price']:.2f}, {r['open'] / 1e6:.1f}M open contracts, moves {r['ratio']:.2f} times implied ({100 * r['iv']:.0f}% against {100 * r['v20']:.0f}% and {100 * r['v60']:.0f}%), "
              f"{'a fund, no reports' if r['symbol'] in I.FUNDS else 'next report ' + str(r['report'] or 'not found')}. Calls {strikes('call', r['price'], r['iv'], T)}. Puts {strikes('put', r['price'], r['iv'], T)}")
    bare = unpriced(best, now, e)
    if bare:
        print(f"No option price saved today for {len(bare)} of these: {', '.join(bare)}. Do steps 3 and 4 for them, or say how many were priced.")
    five = date(today.year - 5, today.month, min(today.day, 28))
    print("get_equity_historicals " + pull([r["symbol"] for r in best], five))
    return 0


if __name__ == "__main__":
    sys.exit(main())
