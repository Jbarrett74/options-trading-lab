"""What an option would sell for if the stock goes to X by day Y, in dollars after fees. Reads saved pulls, never calls the broker.

    python3 tools/archive_pulls.py && python3 tools/what_if.py          every open trade
    python3 tools/what_if.py NU 14 call 2027-01-15                      a contract you are looking at, as if bought at the ask now

The prices come from the Black-Scholes code of the GitHub skill options-strategy-advisor. Its own default guesses volatility from
the stock's past swings. On 2,282 real quotes saved in December 2026 that missed the middle price by 67% in the middle case
(90 days of swings) or 118% (30 days). Here the volatility is the one that gives today's middle price, and it is held still. Each number is what you would get at the bid: the model price less half of today's bid/ask gap.
Time runs on the clock of the odds tool: a day without a session counts 0.2 of a market day (desk/results/odds_clock.md).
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

ET = R.ET


def model(right, stock, strike, years, vol):
    """One option's price per share from the GitHub skill, never under what it is worth if used at once."""
    now = max(stock - strike, 0) if right == "C" else max(strike - stock, 0)
    if years <= 0 or stock <= 0:
        return now
    o = OptionPricer(stock, strike, years, I.RATE, vol)
    return max(float(o.call_price() if right == "C" else o.put_price()), now)


def fit(right, stock, strike, years, bid, ask):
    """The volatility that gives the middle price, or None when none does. A deep one trades at about what it is worth if used at once.
    Any volatility near zero gives that, so it gets 1%, as long as that worth lies inside the bid and ask."""
    lo, hi, mid = 0.01, 8.0, (bid + ask) / 2
    if mid <= model(right, stock, strike, years, lo):
        return lo if 0 < bid and model(right, stock, strike, years, lo) <= ask else None
    if mid >= model(right, stock, strike, years, hi):
        return None
    for _ in range(50):
        v = (lo + hi) / 2
        lo, hi = (v, hi) if model(right, stock, strike, years, v) < mid else (lo, v)
    return (lo + hi) / 2


class Trade:
    """legs: [dict(side long or short, right C or P, strike, bid, ask)]. at: the time the quotes and the stock price belong to."""

    def __init__(s, legs, stock, expiry, at, dividend=None):
        s.legs, s.stock, s.at, s.clock = legs, stock, at, {}
        s.end = datetime.fromisoformat(expiry + "T16:00:00").replace(tzinfo=ET)
        s.ex, s.pay = (datetime.fromisoformat(dividend[0]).date(), float(dividend[1])) if dividend and dividend[0] else (None, 0.0)
        s.half = sum(l["ask"] - l["bid"] for l in legs) / 2
        s.vols = [fit(l["right"], stock - s.due(at), l["strike"], s.years(at), l["bid"], l["ask"]) for l in legs]
        if None in s.vols:
            raise ValueError("no volatility fits this quote and stock price")

    def years(s, t):
        if t >= s.end:
            return 0.0
        if t not in s.clock:                                  # asked for the same time hundreds of times
            s.clock[t] = I.years(t, [s.end])[0]
        return s.clock[t]

    def due(s, t):                                            # a dividend that still comes out of the stock price before expiry
        return s.pay if s.ex and t.astimezone(ET).date() < s.ex <= s.end.date() else 0.0

    def value(s, stock, t):
        """The middle price per share with the stock there at that time."""
        return sum((1 if l["side"] == "long" else -1) * model(l["right"], stock - s.due(t), l["strike"], s.years(t), v) for l, v in zip(s.legs, s.vols))

    def bid(s, stock, t):
        """What it sells for per share with the stock there at that time."""
        return max(s.value(stock, t) - s.half, 0.0)

    def stock_for(s, price, t, stock=None):
        """The stock price from which on it sells for that price at that time, or None. In profit already, that is how far the stock can
        go the wrong way."""
        x0 = stock or s.stock
        up = 1 if s.value(x0 * 1.5, t) >= s.value(x0 * 0.5, t) else -1      # a call gains on the way up. Far apart, because near the price both can be 0
        grid = [x0 * (1 + up * k / 400) for k in range(0, 1201 if up > 0 else 390)]
        if s.bid(x0, t) < price:
            return next((x for x in grid if s.bid(x, t) >= price), None)
        good = x0
        for k in range(1, 390 if up > 0 else 1201):
            x = x0 * (1 - up * k / 400)
            if s.bid(x, t) < price:
                break
            good = x
        return good


def closes(at, sell_by, parts=3):
    """Up to three session closes from the next one to the last sell day, evenly spread."""
    if sell_by < at.astimezone(ET).date():
        return []
    s = I.mcal.get_calendar("NYSE").schedule(start_date=at.astimezone(ET).date(), end_date=sell_by)["market_close"]
    t = [x.to_pydatetime() for x in s if x.to_pydatetime() > at]
    return [t[math.ceil(len(t) * k / parts) - 1] for k in range(1, parts + 1)] if len(t) > parts else t


def day(t):
    t = t.astimezone(ET)
    return f"{t:%a} {t.month}/{t.day}"


def table(tr, paid, qty, sell_by, sell_at=None, stock=None, now=None):
    """Lines of text: dollars made or lost by stock price and date, the day half of it is gone, and the stock price the sale needs.
    sell_at: the price of the sell order, or [(price, how many)] when it covers only some or there are two, lowest first.
    stock and now: where to start from when the stock has moved since the option quote."""
    stock, now = stock or tr.stock, now or tr.at
    sales = [] if not sell_at else [(sell_at, qty)] if isinstance(sell_at, (int, float)) else list(sell_at)
    days = closes(now, sell_by)
    if not days:
        return ["  What if: the last sell day has passed."]
    normal = max(tr.vols) * math.sqrt(I.years(now, [days[-1]])[0])
    step, capped = min((1, 2, 3, 5, 7.5, 10, 15, 20, 30), key=lambda x: abs(x - 50 * normal)), False
    out = [f"  What if, in dollars after fees (paid {paid:.2f}, stock {stock:.2f}, a normal swing by the last day is {100 * normal:.0f}%):",
           "    stock at".ljust(24) + "".join(f"{day(t):>10}" for t in days)]
    for k in (2, 1, 0, -1, -2):
        x, row = stock * (1 + k * step / 100), ""
        for t in days:
            v, rest, total = tr.bid(x, t), qty, 0.0
            hit = any(v >= p for p, _ in sales)                    # on the way there the sell order fills, so it makes no more than that
            capped |= hit
            for p, n in sales:
                total, rest = total + C.result(min(v, p), paid, min(n, rest), len(tr.legs)), rest - min(n, rest)
            total += C.result(v, paid, rest, len(tr.legs))
            row += f"{total:+,.0f}{'*' if hit else ''}".rjust(10)
        out.append(f"    {x:>8.2f} ({f'{k * step:+g}%' if k else 'no change'})".ljust(24) + row)
    if capped:
        out.append("    * " + (f"sold at {sales[0][0]:.2f}" if len(sales) == 1 and sales[0][1] >= qty else ", ".join(f"{n} of {qty} sold at {p:.2f}" for p, n in sales)) + " before it gets there.")
    first = tr.bid(stock, now)
    half = next((t for t in closes(now, sell_by, 999) if tr.bid(stock, t) <= first / 2), None)
    if first >= 0.01:
        out.append(f"  If the stock stays at {stock:.2f}, half of the {first:.2f} it sells for is gone by {day(half)}." if half else
                   f"  If the stock stays at {stock:.2f}, more than half of the {first:.2f} it sells for is left on the last sell day.")
    for label, p in [("to get back what it cost", paid + 2 * C.FEE * len(tr.legs) / 100)] + [(f"to sell at {p:.2f}", p) for p in sorted({p for p, _ in sales})]:
        need = [tr.stock_for(p, t, stock) for t in days]
        out.append(f"  Stock price it needs {label}: " + ", ".join(f"{n:.2f} ({100 * (n / stock - 1):+.0f}%) on {day(t)}" if n else f"out of reach on {day(t)}" for n, t in zip(need, days)) + ".")
    return out + ["  Holds today's volatility still. A report or a calm market changes it."]


def contract(symbol, strike, right, expiry, arch=C.ARCH):
    """(contract id, newest saved quote) of one contract."""
    with gzip.open(os.path.join(arch, "option_instruments.csv.gz"), "rt", newline="") as f:
        i = next((r["id"] for r in csv.DictReader(f) if (r["symbol"], r["expiration_date"], (r["type"] or "?")[0].upper()) == (symbol, expiry, right)
                  and r["strike"] and float(r["strike"]) == strike), None)
    return i, (C.B.latest_quotes({i}, os.path.join(arch, "option_quotes.csv.gz")).get(i) if i else None)


def spot(symbol, quote_time, arch=C.ARCH):
    """The stock price at the time of the option quote: the saved stock quote nearest to it within 20 minutes, else that day's close when
    the option quote is from the close. An older or newer price would give a wrong volatility and turn a gain into a loss."""
    best = None
    with gzip.open(os.path.join(arch, "equity_quotes.csv.gz"), "rt", newline="") as f:
        for r in csv.DictReader(f):
            if r["symbol"] == symbol and r.get("venue_last_trade_time") and float(r["last_trade_price"] or 0) > 0:
                gap = abs((R.utc(r["venue_last_trade_time"]) - quote_time).total_seconds())
                if gap <= 1200 and (best is None or gap < best[0]):
                    best = (gap, float(r["last_trade_price"]))
    if best:
        return best[1]
    if I.last_close(quote_time + timedelta(minutes=1))[1] == quote_time:
        d = quote_time.astimezone(ET).date()
        return next((b["close"] for b in reversed(C.pulls(symbol, arch).get("day") or []) if b["t"].date() == d), None)
    return None


def start(symbol, legs, expiry, arch=C.ARCH):
    """(Trade, stock price to start from, time to start from, its price per share there or None). The last one is filled when the stock
    has moved since the option quote, as on a Sunday night. legs carry bid, ask and time. Raises ValueError when a price is missing."""
    at = R.utc(min(l["time"] for l in legs))
    is_open, close = I.last_close(at)
    at = at if is_open else close                             # a quote from the closing auction belongs to that close
    then, s = spot(symbol, at, arch), C.last_equity({symbol}, arch).get(symbol)
    if not then:
        raise ValueError("no stock price from the time of the option quote, pull both together")
    tr = Trade(legs, then, expiry, at, I.load_dividends(os.path.join(arch, "robinhood")).get(symbol))
    if not s or s["time"] <= at or abs(s["price"] / then - 1) < 0.003:       # minutes after the close count too: that is when reports come out
        return tr, then, at, None
    is_open, nxt, *_ = C.sessions(s["time"])
    t = s["time"] if is_open else R.utc(nxt[1])
    return (tr, s["price"], t, tr.bid(s["price"], t)) if t < tr.end else (tr, then, at, None)


def moved(tr, stock, t, price, paid, qty):
    """One line on what the stock's move since the option quote does to it."""
    return (f"  The option price is from {C.when(tr.at)}, with the stock at {tr.stock:.2f}. With the stock at {stock:.2f} it sells for about {price:.2f} "
            f"at {C.when(t)}, {C.money(C.result(price, paid, qty, len(tr.legs)))}. An estimate.")


def one(symbol, legs, expiry, paid, qty, sell_by, sell_at, arch=C.ARCH):
    """The table for one trade."""
    try:
        tr, stock, t, price = start(symbol, legs, expiry, arch)
    except ValueError as e:
        return [f"  What if: not found ({e})."]
    return ([] if price is None else [moved(tr, stock, t, price, paid, qty)]) + table(tr, paid, qty, sell_by, sell_at, stock, t)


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
