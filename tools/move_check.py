"""One stock's move against its own past, from the newest saved pulls. Facts only, no advice. Never calls the broker.

    python3 tools/archive_pulls.py
    python3 tools/move_check.py NVDA [--since "2026-12-27 16:25"] [--with QQQ,AMD]

Pull first: get_equity_quotes for the stock and what it is compared with, and get_equity_historicals with interval day,
bounds regular, from 2019-01-01. For news add interval 5minute, bounds all_day_trading, from the last close. For "does the early
price tell the open" add interval hour, bounds all_day_trading, for the last six months.
--since is when the news came out, in New York time.
It prints the price and its time, how big the move is against a normal day, what happened from the news on, and three counts:
how often a similar opening gap went on in the same direction, and how often the 9pm and 9am prices pointed the same way as the open.
"""
import argparse, os, statistics as st, sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_in as C
import reconcile as R

ET = R.ET


def after_gap(day, move):
    """Sessions that opened between half and twice this move, same direction: (n, went on from the open, mean open to close %, low %, high %)."""
    lo, hi, k = abs(move) / 2, abs(move) * 2, 1 if move > 0 else -1
    g = [(b["close"] / b["open"] - 1) * k for a, b in zip(day, day[1:]) if lo <= (b["open"] / a["close"] - 1) * k <= hi]
    return (len(g), sum(x > 0 for x in g), 100 * st.mean(g) * k, 100 * lo, 100 * hi) if g else (0, 0, 0.0, 100 * lo, 100 * hi)


def early(day, hour, at, least=0.003):
    """How often the price at 9pm the evening before (at=20) or 9am the same day (at=8) pointed the way of the open: (hits, n)."""
    h = {(b["t"].astimezone(ET).date(), b["t"].astimezone(ET).hour): b["close"] for b in hour}
    hits = n = 0
    for a, b in zip(day, day[1:]):
        d = b["t"].date()
        p = h.get((d - timedelta(days=1), 20)) if at == 20 else h.get((d, at))
        if p and abs(p / a["close"] - 1) >= least and b["open"] != a["close"]:
            n += 1
            hits += (p > a["close"]) == (b["open"] > a["close"])
    return hits, n


def since_news(bars, t0, now_price, now_time):
    """(price before, high, low, last, share of the biggest move kept %) from the news on, or None. The quote counts as the last price."""
    before, later = [b for b in bars if b["t"] < t0], [b for b in bars if b["t"] >= t0]
    if not before or not later:
        return None
    last = now_price if now_time >= later[-1]["t"] else later[-1]["close"]
    p, hi, lo = before[-1]["close"], max([b["high"] for b in later] + [last]), min([b["low"] for b in later] + [last])
    top = hi if hi - p >= p - lo else lo
    return p, hi, lo, last, 100 * (last - p) / (top - p) if top != p else 0.0


def report(symbol, since=None, others=("QQQ",), now=None, arch=C.ARCH):
    now, out = now or datetime.now(timezone.utc), []
    q = C.last_equity({symbol, *others}, arch)
    if symbol not in q:
        return f"{symbol}: price not found, pull get_equity_quotes first."
    for s in (symbol, *others):
        if s not in q:
            out.append(f"{s}: not found.")
            continue
        x = q[s]
        mins = (now - x["time"]).total_seconds() / 60
        line = f"{s} {x['price']:.2f} at {C.when(x['time'])}" + ("" if x["regular"] else " (outside regular hours, thin)")
        last, on = C.close_before(x, now)
        if last:
            line += f", {100 * (x['price'] / last - 1):+.2f}% from the last close {last:.2f} ({on})"
        if x["bid"] and x["ask"]:
            line += f". Bid {x['bid']:.2f}, ask {x['ask']:.2f}"
        out.append(line + (f". {mins / 60:.1f} HOURS OLD, pull it again." if mins > 60 and (C.sessions(now)[0] or not x["regular"]) else "."))
    p = C.pulls(symbol, arch)
    day, x = p.get("day") or [], q[symbol]
    last = C.close_before(x, now)[0]
    if not last:
        return "\n".join(out + ["Last close: not found, so the move cannot be compared. Pull get_equity_quotes again."])
    move = x["price"] / last - 1
    if len(day) < 60:
        out.append("Daily prices: not found, pull get_equity_historicals (day, regular, from 2019-01-01).")
        return "\n".join(out)
    size = [abs(b["close"] / a["close"] - 1) * 100 for a, b in zip(day, day[1:])]
    norm = st.median(size[-20:])
    out.append(f"A normal day for {symbol}: {norm:.1f}% either way (last 20 sessions), {st.median(size[-250:]):.1f}% over the last year. This move is {abs(move) * 100 / norm:.1f} of a normal day.")
    if since:
        s = since_news(p.get("5minute") or [], since, x["price"], x["time"])
        out.append(f"Since {C.when(since)}: {s[0]:.2f} just before, high {s[1]:.2f}, low {s[2]:.2f}, last {s[3]:.2f}. " +
                   (f"{s[4]:.0f}% of the biggest move is left." if s[4] > 0 else "The whole first move is gone.") if s
                   else "Around the news: not found, pull get_equity_historicals (5minute, all_day_trading, from the last close).")
    if abs(move) < 0.002:
        out.append("Under 0.2% from the last close, too small to point either way.")
    else:
        n, on, mean, lo, hi = after_gap(day, move)
        out.append(f"Opened {lo:.1f} to {hi:.1f}% {'up' if move > 0 else 'down'} {n} times since {day[0]['t']:%Y}. " +
                   (f"It went on {'up' if move > 0 else 'down'} from the open {on} times ({100 * on / n:.0f}%), average {mean:+.2f}% from open to close." if n else "No case to compare with."))
    if p.get("hour"):
        first = p["hour"][0]["t"].astimezone(ET)
        a, b = early(day, p["hour"], 20), early(day, p["hour"], 8)
        out.append(f"Moves of 0.3% or more since {first.month}/{first.day}/{first.year}: the 9pm price the evening before pointed the way of the open {a[0]} of {a[1]} times, the 9am price {b[0]} of {b[1]}.")
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("symbol")
    ap.add_argument("--since", help='New York time, "2026-12-27 16:25"')
    ap.add_argument("--with", dest="others", default="QQQ")
    ap.add_argument("--now", help="ISO time, for tests")
    a = ap.parse_args(argv)
    t0 = datetime.fromisoformat(a.since).replace(tzinfo=ET) if a.since else None
    print(report(a.symbol.upper(), t0, tuple(s for s in a.others.upper().split(",") if s and s != a.symbol.upper()), R.utc(a.now) if a.now else None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
