"""What an option would sell for if the stock goes to X by day Y, in dollars after fees. Reads saved pulls, never calls the broker.

    python3 tools/archive_pulls.py && python3 tools/what_if.py          every open trade
    python3 tools/what_if.py NU 14 call 2027-01-15                      a contract you are looking at, as if bought at the ask now

The prices come from the Black-Scholes code of the GitHub skill options-strategy-advisor. Its own default guesses volatility from
the stock's past swings and was up to 0.34 off on real quotes. Here the volatility is the one that gives today's middle
price, and it is held still. Each number is what you would get at the bid: the model price less half of today's bid/ask gap.
Before a report options get dearer and after it cheaper, which this cannot know. American puts can be worth a little more.
"""
import argparse, csv, gzip, math, os, sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(ROOT, "skills", "options-strategy-advisor", "scripts")]
import check_in as C  # noqa: E402
import idea_odds as I  # noqa: E402
import reconcile as R  # noqa: E402
from black_scholes import OptionPricer  # noqa: E402

ET, YEAR = R.ET, 365 * 86400


def model(right, stock, strike, years, vol):
    """One option's price per share from the GitHub skill, never under what it is worth if used at once."""
    now = max(stock - strike, 0) if right == "C" else max(strike - stock, 0)
    if years <= 0 or stock <= 0:
        return now
    o = OptionPricer(stock, strike, years, I.RATE, vol)
    return max(float(o.call_price() if right == "C" else o.put_price()), now)


def fit(right, stock, strike, years, mid):
    """The volatility that gives the middle price, or None when no volatility does."""
    lo, hi = 0.01, 8.0
    if not model(right, stock, strike, years, lo) < mid < model(right, stock, strike, years, hi):
        return None
    for _ in range(50):
        v = (lo + hi) / 2
        lo, hi = (v, hi) if model(right, stock, strike, years, v) < mid else (lo, v)
    return (lo + hi) / 2


class Trade:
    """legs: [dict(side long or short, right C or P, strike, bid, ask)]. at: the time the quotes and the stock price belong to."""

    def __init__(s, legs, stock, expiry, at, dividend=None):
        s.legs, s.stock, s.at = legs, stock, at
        s.end = datetime.fromisoformat(expiry + "T16:00:00").replace(tzinfo=ET)
        s.ex, s.pay = (datetime.fromisoformat(dividend[0]).date(), float(dividend[1])) if dividend and dividend[0] else (None, 0.0)
        s.half = sum(l["ask"] - l["bid"] for l in legs) / 2
        s.vols = [fit(l["right"], stock - s.due(at), l["strike"], s.years(at), (l["bid"] + l["ask"]) / 2) for l in legs]
        if None in s.vols:
            raise ValueError("no volatility fits this quote, it is too old or the bid is empty")

    def years(s, t):
        return (s.end - t).total_seconds() / YEAR

    def due(s, t):                                            # a dividend that still comes out of the stock price before expiry
        return s.pay if s.ex and t.astimezone(ET).date() < s.ex <= s.end.date() else 0.0

    def bid(s, stock, t):
        """What it sells for per share with the stock there at that time."""
        v = sum((1 if l["side"] == "long" else -1) * model(l["right"], stock - s.due(t), l["strike"], s.years(t), v) for l, v in zip(s.legs, s.vols))
        return max(v - s.half, 0.0)

    def stock_for(s, price, t):
        """The stock price at which it sells for that price at that time, nearest to today's, or None."""
        grid = [s.stock * (1 + k / 400) for k in range(0, 1201)]
        for g in (grid, [s.stock * (1 - k / 400) for k in range(0, 390)]):
            hit = next((x for x in g if s.bid(x, t) >= price), None)
            if hit:
                return hit
        return None


def closes(at, sell_by, parts=3):
    """Up to three session closes from the next one to the last sell day, evenly spread."""
    if sell_by < at.astimezone(ET).date():
        return []
    s = I.mcal.get_calendar("NYSE").schedule(start_date=at.astimezone(ET).date(), end_date=sell_by)["market_close"]
    t = [x.to_pydatetime() for x in s if x.to_pydatetime() > at]
    return [t[math.ceil(len(t) * k / parts) - 1] for k in range(1, parts + 1)] if len(t) > parts else t


def table(tr, paid, qty, sell_by, sell_at=None):
    """Lines of text: dollars made or lost by stock price and date, then the stock price the sale needs."""
    days = closes(tr.at, sell_by)
    if not days:
        return ["  What if: the last sell day has passed."]
    normal = max(tr.vols) * math.sqrt((days[-1] - tr.at).total_seconds() / YEAR)
    step = min((1, 2, 3, 5, 7.5, 10, 15, 20, 30), key=lambda x: abs(x - 50 * normal))
    day = lambda t: f"{t.astimezone(ET):%a} {t.astimezone(ET).month}/{t.astimezone(ET).day}"  # noqa: E731
    out = [f"  What if, in dollars after fees (paid {paid:.2f}, stock {tr.stock:.2f}, a normal swing by the last day is {100 * normal:.0f}%):",
           "    stock at".ljust(24) + "".join(f"{day(t):>10}" for t in days)]
    for k in (2, 1, 0, -1, -2):
        x = tr.stock * (1 + k * step / 100)
        out.append(f"    {x:>8.2f} ({f'{k * step:+g}%' if k else 'no change'})".ljust(24) + "".join(f"{C.result(tr.bid(x, t), paid, qty, len(tr.legs)):>+10,.0f}" for t in days))
    for label, p in (("to get back what it cost", paid + 2 * C.FEE * len(tr.legs) / 100), (f"to sell at {sell_at:.2f}" if sell_at else "", sell_at)):
        if p:
            need = [tr.stock_for(p, t) for t in days]
            out.append(f"  Stock price it needs {label}: " + ", ".join(f"{n:.2f} on {day(t)}" if n else f"out of reach on {day(t)}" for n, t in zip(need, days)) + ".")
    return out + ["  Holds today's volatility still. A report or a calm market changes it."]


def contract(symbol, strike, right, expiry, arch=C.ARCH):
    """(contract id, newest saved quote) of one contract."""
    with gzip.open(os.path.join(arch, "option_instruments.csv.gz"), "rt", newline="") as f:
        i = next((r["id"] for r in csv.DictReader(f) if (r["symbol"], r["expiration_date"], (r["type"] or "?")[0].upper()) == (symbol, expiry, right)
                  and r["strike"] and float(r["strike"]) == strike), None)
    return i, (C.B.latest_quotes({i}, os.path.join(arch, "option_quotes.csv.gz")).get(i) if i else None)


def spot(symbol, quote_time, arch=C.ARCH):
    """The stock price that belongs to the option quote: the last regular-hours price when the quote is from the last close."""
    s = C.last_equity({symbol}, arch).get(symbol)
    if not s:
        return None
    return s["price"] if s["regular"] and abs((s["time"] - quote_time).total_seconds()) < 1200 else s["day_price"]


def one(symbol, legs, expiry, paid, qty, sell_by, sell_at, arch=C.ARCH):
    """The table for one trade. legs carry bid, ask and time."""
    at = R.utc(min(l["time"] for l in legs))
    is_open, close = I.last_close(at)
    at = at if is_open else close                             # a quote from the closing auction belongs to that close
    s = spot(symbol, at, arch)
    if not s:
        return ["  What if: no stock price saved, pull get_equity_quotes."]
    try:
        tr = Trade(legs, s, expiry, at, I.load_dividends(os.path.join(arch, "robinhood")).get(symbol))
    except ValueError as e:
        return [f"  What if: not found ({e})."]
    return table(tr, paid, qty, sell_by, sell_at)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("contract", nargs="*", help="SYMBOL STRIKE call|put YYYY-MM-DD, left out: every open trade")
    a = ap.parse_args(argv)
    if not a.contract:
        for name, lines in C.what_if():
            print("\n".join([name] + lines))
        return 0
    if len(a.contract) != 4 or a.contract[2][:1].lower() not in "cp":
        ap.error("give SYMBOL STRIKE call|put YYYY-MM-DD, or nothing for the open trades")
    sym, strike, right, expiry = a.contract[0].upper(), float(a.contract[1]), a.contract[2][0].upper(), a.contract[3]
    i, q = contract(sym, strike, right, expiry)
    if not q:
        print(f"No saved quote for {' '.join(a.contract)}: pull get_option_instruments and get_option_quotes, then run tools/archive_pulls.py.", file=sys.stderr)
        return 2
    sale = math.ceil(q["ask"] * 150 - 1e-9) / 100
    print(f"{sym} {strike:g} {'call' if right == 'C' else 'put'}, expires {expiry}, bid {q['bid']:.2f}, ask {q['ask']:.2f}, quote from {C.when(q['updated_at'])}. Bought at the ask, most it can lose ${100 * q['ask'] + C.FEE:.2f}.")
    print("\n".join(one(sym, [dict(side="long", right=right, strike=strike, bid=q["bid"], ask=q["ask"], time=q["updated_at"])], expiry, q["ask"], 1, I.sell_day(expiry), sale)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
