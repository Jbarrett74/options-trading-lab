"""Every open real trade in plain numbers, from the newest saved pulls. Reads only, never calls the broker.

    python3 tools/check_in.py --pulls                                 the calls to make first, with the ids filled in
    python3 tools/archive_pulls.py && python3 tools/check_in.py       the numbers
    python3 tools/check_in.py --odds                                  also holding against selling now, single calls and puts

It prints the time and the next sessions, then for each trade what it sells for now, the result if sold now, the working sell
order and the last sell day, then the open risk against the limit, the loss pause and the all-time result.
Sell price: the bid for what we own, the ask for what we sold. Fees: $0.02 per contract per leg each way, what Robinhood
charges. --odds uses tools/idea_odds.py and $0.04. Exit codes: 0 printed, 2 positions or orders missing.
"""
import argparse, glob, gzip, json, os, sys
from datetime import datetime, timedelta, timezone

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_snapshot as B
import idea_odds as I
import reconcile as R

ET, FEE = R.ET, 0.02
ARCH = os.path.join(R.ROOT, "data", "archive")


def when(t):
    t = R.utc(t).astimezone(ET)
    return f"{t:%a} {t.month}/{t.day} {t.hour % 12 or 12}:{t:%M}{'am' if t.hour < 12 else 'pm'} ET"


def last_equity(symbols, arch=ARCH, files=6):
    """{symbol: dict(price, time, pulled, regular, close, close_date, bid, ask, day_price, day_time)}. The newest trade wins, in or outside
    regular hours. pulled: when we asked. day_price and day_time: the last trade in regular hours."""
    out = {}
    for path in sorted(glob.glob(os.path.join(arch, "robinhood", "*.jsonl.gz")), reverse=True)[:files]:
        for line in gzip.open(path, "rt"):
            if '"get_equity_quotes"' not in line[:300]:
                continue
            try:
                rec = json.loads(line)
                rows, asked = I.payload(rec["output"])["results"], R.utc(rec["ts_utc"])
            except (KeyError, TypeError, ValueError):
                continue
            for x in rows:
                q = (x or {}).get("quote") or {}
                got = [(R.utc(q[t]), float(q[p]), reg) for p, t, reg in (("last_trade_price", "venue_last_trade_time", True),
                       ("last_non_reg_trade_price", "venue_last_non_reg_trade_time", False)) if q.get(p) and q.get(t)]
                s = q.get("symbol")
                if s in symbols and got:
                    t, p, reg = max(got)
                    if s not in out or (t, asked) >= (out[s]["time"], out[s]["pulled"]):
                        num = lambda k: float(q[k]) if q.get(k) else None  # noqa: E731
                        out[s] = dict(price=p, time=t, pulled=asked, regular=reg, close=num("adjusted_previous_close"), close_date=q.get("previous_close_date"),
                                      bid=num("bid_price"), ask=num("ask_price"), day_price=num("last_trade_price"),
                                      day_time=R.utc(q["venue_last_trade_time"]) if q.get("venue_last_trade_time") else None)
        if set(symbols) <= set(out):
            break
    return out


def pulls(symbol, arch=ARCH, files=6):
    """{interval: [bar]} for one stock from the last saved files, gap fill left out, times as aware datetimes. Daily bars are
    regular hours, 5minute and hour bars all day."""
    out = {}
    for path in sorted(glob.glob(os.path.join(arch, "robinhood", "*.jsonl.gz")))[-files:]:
        for line in gzip.open(path, "rt"):
            if '"get_equity_historicals"' not in line[:300] or f'"{symbol}"' not in line[:2000]:
                continue
            r = json.loads(line)
            i = r.get("input") or {}
            key, bounds = i.get("interval"), i.get("bounds") or "regular"
            if i.get("adjustment_type", "split") != "split" or bounds != ("regular" if key == "day" else "all_day_trading"):
                continue
            try:
                res = I.payload(r["output"])["results"]
            except (KeyError, TypeError, ValueError):
                continue
            for x in res:
                if x.get("symbol") == symbol:
                    out.setdefault(key, {}).update((b["begins_at"], b) for b in x["bars"] if not b.get("interpolated"))
    f = float
    return {k: [dict(t=R.utc(t), open=f(b["open_price"]), close=f(b["close_price"]), high=f(b["high_price"]), low=f(b["low_price"]),
                     volume=f(b.get("volume") or 0)) for t, b in sorted(v.items())] for k, v in out.items()}


def close_before(x, now):
    """(price, date) of the last finished session. Robinhood's "previous close" stays the day before's until the next session, so on a
    weekday evening the day's own last price counts, when it is from the last 20 minutes of the session."""
    is_open, close = I.last_close(now)
    d = str(close.astimezone(ET).date())
    if not is_open and x["day_time"] and x["day_price"] and d > (x["close_date"] or "") and close - timedelta(minutes=20) <= x["day_time"] <= close + timedelta(minutes=20):
        return x["day_price"], d
    return x["close"], x["close_date"]


def stale(x, now):
    """Is this stock price too old to use? While the market is open, a trade from over 15 minutes ago. While it is shut, a pull from over
    an hour ago, because stocks trade at night too."""
    is_open, _ = I.last_close(now)
    return (now - x["time"]).total_seconds() > 900 if is_open else (now - x["pulled"]).total_seconds() > 3600


def sessions(now, days=16):
    """(open now?, first session still to finish, closed weekdays, early closes) for the next days."""
    d = now.astimezone(ET).date()
    s = I.mcal.get_calendar("NYSE").schedule(start_date=d, end_date=d + timedelta(days=days))
    rows = [(i.date(), a.to_pydatetime(), b.to_pydatetime()) for i, a, b in zip(s.index, s["market_open"], s["market_close"])]
    have = {r[0] for r in rows}
    shut = [x for x in (d + timedelta(days=k) for k in range(days + 1)) if x.weekday() < 5 and x not in have]
    early = [(r[0], r[2].astimezone(ET)) for r in rows if r[2].astimezone(ET).hour < 16]
    ahead = [r for r in rows if r[2] > now]
    return bool(ahead and ahead[0][1] <= now), ahead[0], shut, early


def worth(legs, quotes):
    """(what it sells for now, middle price, oldest quote time) per share, or None when a leg has no quote."""
    sell = mid = 0.0
    times = []
    for l in legs:
        q = quotes.get(l.get("instrument_id"))
        if not q:
            return None
        k = 1 if l["side"] == "long" else -1
        sell += q["bid"] if k > 0 else -q["ask"]
        mid += k * (q["bid"] + q["ask"]) / 2
        times.append(q["updated_at"])
    return round(sell, 4), round(mid, 4), min(times)


def result(price, paid, qty, legs):
    """Dollars made or lost after fees both ways. At 0 there is no sale, so no second fee."""
    return round((price - paid) * 100 * qty - (2 if price else 1) * FEE * legs * qty, 2)


def pause(closed, rules, now):
    """(paused?, realized this week, losses in a row now), by the rule of tools/risk_gate.py: a losing streak pauses the week it ends in."""
    day = lambda c: R.utc(c["closed_at"]).astimezone(ET).date()  # noqa: E731
    today = now.astimezone(ET).date()
    monday = today - timedelta(days=today.weekday())
    week = sum(c["pnl"] for c in closed if monday <= day(c) <= today)
    streak, newest = 0, max((day(c) for c in closed), default=None)
    for c in sorted(closed, key=lambda c: R.utc(c["closed_at"]), reverse=True):
        if c["pnl"] >= 0:
            break
        streak += 1
    k = rules["kill_switch"]
    return week <= -k["weekly_realized_loss"] or (streak >= k["loss_streak"] and newest >= monday), round(week, 2), streak


def hold_or_sell(p, quote, sell_at, now, arch=ARCH):
    """How often the sell price is reached by the last sell day. First at the option's own price, which takes no view, then from the
    stock's past moves when it has 20 separate stretches of that length. CoreWeave had 4 and they said 77 to 87%, where an outside
    recheck said about 60% (desk/notes/2026-12-24_big_trade_search.md). When the stock has moved since the option quote, both start
    from the stock's new price and the option price that goes with it."""
    import what_if as W
    bars = pulls(p["ticker"], arch).get("day")
    if not bars:
        return "  Odds: not found, pull get_equity_historicals (day, five years) for the stock."
    leg = dict(p["legs"][0], bid=quote["bid"], ask=quote["ask"], time=quote["updated_at"])
    try:
        tr, spot, at, moved = W.start(p["ticker"], [leg], p["expiry"], arch)
    except ValueError as e:
        return f"  Odds: not found ({e})."
    bid, ask = (quote["bid"], quote["ask"]) if moved is None else (moved, moved + 2 * tr.half)
    if bid >= sell_at:
        return (f"  Odds: it already sells for {bid:.2f}, at or above the {sell_at:.2f} sale price. By the plan that is a sale." if moved is None else
                f"  Odds: with the stock at {spot:.2f} it should sell for about {bid:.2f}, at or above the {sell_at:.2f} sale price. That is an estimate and nothing is "
                f"sold yet. Pull the option quote again while the market is open.")
    b = pd.DataFrame(bars)[["high", "low", "close"]].set_index(pd.to_datetime([x["t"].date() for x in bars]))
    reports = I.load_reports(os.path.join(arch, "robinhood")).get(p["ticker"], [])
    c = dict(symbol=p["ticker"], kind={"C": "call", "P": "put"}[leg["right"]], strike=leg["strike"], expiry=p["expiry"],
             sell_by=str(I.sell_day(p["expiry"])), spot=spot, bid=bid, ask=ask, sell_at=sell_at, reports=reports,
             earnings="none" if p["ticker"] in I.FUNDS or p["ticker"] in I.rules()["allowed_tickers"] else
             next((d for d in reports if d >= str(at.astimezone(ET).date())), None), dividend=I.load_dividends(os.path.join(arch, "robinhood")).get(p["ticker"]))
    try:
        j = I.judge(c, b, at)
    except ValueError as e:
        return f"  Odds: not found ({e})."
    fair, rest = I.fair_chance(j, j["days"])
    diff = 100 * (fair * sell_at + (1 - fair) * (rest if rest == rest else 0) - bid)
    each = f" (for one of {p['qty']})" if p["qty"] > 1 else ""
    out = (f"  Odds at a fair option price, stock {spot:.2f}, option {bid:.2f}: reaches {sell_at:.2f} by the last sell day about {100 * fair:.0f}% of the time, "
           f"else ends near {rest:.2f} on average. Holding is then worth {money(diff)} against selling{each}" + (", close to even." if abs(diff) < 10 * bid else "."))
    ways = [v for v in [x for x, _ in j["odds"].values()] + list(j["now"].values()) if v]
    n = min((v[3] for v in ways), default=0) // j["sessions"]
    if n < 20:
        return out + f"\n  Odds from its own past: not used, only about {n} separate stretches since {bars[0]['t'].date()}."
    hit, diff = [100 * v[0] for v in ways], [v[1] + 100 * (c["ask"] - c["bid"]) + 2 * I.FEE for v in ways]
    return out + (f"\n  Odds from its own past: {min(hit):.0f} to {max(hit):.0f}%, holding {money(min(diff))} to {money(max(diff))} against selling{each} "
                  f"(about {n} separate stretches since {bars[0]['t'].date()}).")


def actions(path=os.path.join(R.ROOT, "STATUS.md")):
    """The dated questions of STATUS.md, each with the trade it stands under."""
    out, name = [], ""
    for l in open(path) if os.path.exists(path) else []:
        name = l.strip("* \n").split(",")[0] if l.startswith("**") else "" if l.startswith("#") else name
        if "ACTION:" in l:
            out.append((f"{name}: " if name else "") + l.strip("- \n"))
    return out


def money(x):
    return f"{'-' if x < 0 else '+'}${abs(x):,.2f}"


def calls(arch=ARCH):
    """The pulls a check-in needs, with ids and dates filled in from the last saved ones."""
    try:
        orders, positions, _, _, as_of = R.load_archive_inputs(os.path.join(arch, "robinhood"))
    except ValueError:
        return "get_accounts, then get_option_positions (nonzero true) and get_option_orders (account number only) for the account ending 8530."
    held = [p for p in positions if float(p.get("quantity") or 0)]
    start = (R.utc(R.archived_orders(os.path.join(arch, "robinhood"))[1]) - timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return "\n".join([
        "Account number: get_accounts, the one ending 8530. In one turn:",
        "  get_option_positions   nonzero true",
        f"  get_option_orders      updated_at_gte {start}, nothing else (every change since the last pull)",
        f"  get_option_quotes      {', '.join(p['option_id'] for p in held) or 'none open'}",
        f"  get_equity_quotes      {', '.join(sorted({p['chain_symbol'] for p in held} | {'SPY'}))}",
        "For --odds also, one call per stock with a single call or put: get_equity_historicals (interval day, start five years back),",
        "  get_earnings_results, get_equity_fundamentals. The saved ones count for six files.",
        "Then: python3 tools/archive_pulls.py && python3 tools/check_in.py"])


def open_trades(arch=ARCH, ledger=R.LEDGER):
    """(open trades with the contract id in every leg, newest option quotes, the reconcile result, time of the pull)."""
    orders, positions, equity, history, as_of = R.load_archive_inputs(os.path.join(arch, "robinhood"))
    rec = R.reconcile(orders, positions, R.read_ledger(ledger), equity, history, None, json.load(open(R.RULES)))
    ids = {p["option_id"] for p in positions if float(p.get("quantity") or 0)}
    facts = B.contract_facts(ids, os.path.join(arch, "option_instruments.csv.gz"))
    for p in rec["snapshot_fragment"]["positions"]:
        for l in p.get("legs", []):
            l["instrument_id"] = next((i for i, f in facts.items() if (f["symbol"], f["expiry"], f["strike"], f["right"]) ==
                                       (p["ticker"], p["expiry"], l["strike"], l["right"])), None)
    return rec["snapshot_fragment"]["positions"], B.latest_quotes(ids, os.path.join(arch, "option_quotes.csv.gz")), rec, as_of


def sell_orders(rec, p):
    """The working sell orders of one open trade: same expiry, strikes and kinds."""
    key = lambda x: {(x["expiry"], l["strike"], l["right"]) for l in x["legs"]}  # noqa: E731
    return [o for o in rec["snapshot_fragment"]["working_orders"] if o["ticker"] == p["ticker"] and o["effect"] == "close" and key(o) == key(p)]


def named(p):
    return f"{p['ticker']} {'/'.join(format(l['strike'], 'g') for l in p['legs'])} " + {"C": "call", "P": "put"}[p["legs"][0]["right"]] + (" spread" if len(p["legs"]) > 1 else "")


def with_quotes(p, quotes):
    """The legs of an open trade that have a saved quote, with bid, ask and time."""
    got = ((l, quotes.get(l["instrument_id"])) for l in p.get("legs", []))
    return [dict(l, bid=q["bid"], ask=q["ask"], time=q["updated_at"]) for l, q in got if q]


def what_if(arch=ARCH, ledger=R.LEDGER):
    """[(trade, lines of the what-if table)] for every open trade, see tools/what_if.py."""
    import what_if as W
    trades, quotes, rec, _ = open_trades(arch, ledger)
    out = []
    for p in trades:
        legs = with_quotes(p, quotes)
        if "legs" not in p:
            out.append((f"{p['ticker']}, expires {p['expiry']}", ["  What if: its opening order is not in the saved list, pull get_option_orders in full."]))
            continue
        mine = sell_orders(rec, p)
        out.append((f"{named(p)}, expires {p['expiry']}", W.one(p["ticker"], legs, p["expiry"], p["net_debit"], p["qty"], I.sell_day(p["expiry"]),
                                                                    sorted((o["limit"], o["left"]) for o in mine if o["limit"] is not None), arch) if len(legs) == len(p["legs"]) else ["  What if: a price is missing, pull get_option_quotes."]))
    return out


def report(now=None, arch=ARCH, ledger=R.LEDGER, odds=False):
    import what_if as W
    now = now or datetime.now(timezone.utc)
    out = []
    is_open, nxt, shut, early = sessions(now)
    _, close = I.last_close(now)
    out.append(f"Now {when(now)}. Market {'OPEN' if is_open else 'closed'}, {'closes' if is_open else 'next opens'} {when(nxt[2] if is_open else nxt[1])}.")
    out.append("Next 16 days: closed " + (", ".join(f"{d:%a} {d.month}/{d.day}" for d in shut) or "no weekday") +
               (". Early close " + ", ".join(when(t) for _, t in early) if early else ". No early close") + ".")
    trades, quotes, rec, as_of = open_trades(arch, ledger)
    rules, age = json.load(open(R.RULES)), (now - R.utc(as_of)).total_seconds() / 60
    out.append(f"Positions and orders pulled {when(as_of)}" + (f", {age / 60:.0f} HOURS AGO: pull them again before saying anything." if age > 60 else "."))
    spots = last_equity({p["ticker"] for p in trades}, arch)
    low = high = risk = guess = 0.0
    shifted = False
    for p in trades:
        exp = datetime.fromisoformat(p["expiry"]).date()
        if "legs" not in p:                                       # bought in an order the saved list does not hold, or legs of unequal size
            low = high = guess = risk = float("nan")
            out.append(f"\n{p['ticker']}, expires {exp:%a} {exp.month}/{exp.day}/{exp.year}: its opening order is not in the saved list, so cost and result are not found. Pull get_option_orders in full.")
            continue
        n, q, paid = len(p["legs"]), p["qty"], p["net_debit"]
        cost = round(paid * 100 * q + FEE * n * q, 2)
        risk += cost
        out.append(f"\n{named(p)}, expires {exp:%a} {exp.month}/{exp.day}/{exp.year}, x{q}. Paid {paid:.2f}, most it can lose ${cost:,.2f}.")
        s = spots.get(p["ticker"])
        if s:
            before, on = close_before(s, now)
            out.append(f"  Stock {s['price']:.2f} at {when(s['time'])}{'' if s['regular'] else ' (outside regular hours)'}" +
                       (f", {100 * (s['price'] / before - 1):+.1f}% from the {on} close" if before else "") + (", TOO OLD, pull it again." if stale(s, now) else "."))
        w = worth(p["legs"], quotes)
        if w and paid > 0:                                        # nobody pays to get rid of something that can only expire
            w = (max(w[0], 0.0), max(w[1], 0.0), w[2])
        if w:
            a, b = result(w[0], paid, q, n), result(w[1], paid, q, n)
            low, high = low + a, high + b
            t = R.utc(w[2])
            old = (now - t).total_seconds() > 900 if is_open else t < close - timedelta(minutes=20)
            out.append(f"  Sells for {w[0]:.2f} {'now' if is_open and not old else 'at that quote'}, middle {w[1]:.3f}: {money(a)} if sold, {money(b)} at the middle. Quote from {when(t)}" +
                       (", TOO OLD, pull it again." if old else "." if is_open else ", the market is closed."))
            try:
                tr, stock, at, moved = W.start(p["ticker"], with_quotes(p, quotes), p["expiry"], arch)
            except ValueError as e:
                moved = None
                out.append(f"  What the stock did since that quote is not counted in: {e}.")
            if moved is not None:
                shifted = True
                out.append(W.moved(tr, stock, at, moved, paid, q))
            guess += a if moved is None else result(moved, paid, q, n)
        else:
            low = high = guess = float("nan")
            out.append("  Price: not found, pull get_option_quotes for every leg (python3 tools/check_in.py --pulls).")
        mine = sell_orders(rec, p)
        for o in mine:
            if o["limit"] is None:
                out.append(f"  Sell order working without a limit price ({o['id']}).")
                continue
            up, part = 100 * (o["limit"] / w[0] - 1) if w and w[0] > 0 else None, f" for {o['left']} of {q}" if o["left"] < q else ""
            far = "" if up is None else f", {up:.0f}% above what it sells for" if up < 300 else ", far above what it sells for"
            out.append(f"  Sell order working at {o['limit']:.2f}{part} ({o['id']}){far}. {money(result(o['limit'], paid, o['left'], n))} if it fills.")
        if not mine:
            out.append("  No sell order working.")
        target = min((o["limit"] for o in mine if o["limit"] is not None), default=round(paid * 1.5 + 0.0049, 2))
        if odds and n == 1 and w:
            out.append(hold_or_sell(p, quotes[p["legs"][0]["instrument_id"]], target, now, arch))
        elif odds:
            out.append("  Odds: not found, the tool prices single calls and puts only.")
        d = I.sell_day(p["expiry"])
        out.append(f"  Last sell day by the three-session rule: {d:%a} {d.month}/{d.day}. A date in STATUS.md wins.")
    cap, gone = rules["total_open_risk"], rec["expired"]
    out.append("\nOpen trades together: " + (f"{money(low)} if sold, {money(high)} at the middle" + (f", about {money(guess)} with the stocks where they are now." if shifted else ".") if low == low else "not found, a price is missing.")
               if trades else "\nNo open trade.")
    out.append("Open risk not found, so no new trade." if risk != risk else f"Open risk ${risk:,.2f} against a ${cap:.0f} limit. " + (f"Room for ${cap - risk:,.2f} more." if risk < cap else "No room for a new trade."))
    stop, week, streak = pause(rec["closed_trades"], rules, now)
    out.append(f"Loss pause: {'ON, no new trades this week' if stop else 'off'} (this week {money(week)} realized, {streak} losses in a row).")
    got = rec["numbers"]["realized_gross"]
    wins = sum(c["pnl"] > 0 for c in rec["closed_trades"])
    out.append(f"Closed trades: {len(rec['closed_trades'])}, {wins} won, {money(got)} before fees. With the open ones: " +
               (f"{money(got + low)} if sold, {money(got + high)} at the middle." if low == low else "not found, a price is missing."))
    for g in gone:
        out.append(f"NOT COUNTED ABOVE: {g['ticker']} ran past its expiry on {g['expiry']} without a closing order. " +
                   (f"It cost ${g['cost']:,.2f}, all lost if it ended worthless." if g["cost"] >= 0 else f"It brought in ${-g['cost']:,.2f}, kept if it ended worthless.") +
                   f" Look at the account for cash or shares, then add the \"expired\" row (top of tools/reconcile.py) for order {g['order'][:8]}.")
    bad = [f["message"] for f in rec["findings"] if f["severity"] == "block"]
    out.append("Ledger against Robinhood: " + ("matches." if rec["status"] == "clean" else "DOES NOT MATCH: " + " | ".join(bad)))
    out += [f"  To fix: {f['message']}" for f in rec["findings"] if f["severity"] == "warn"][:3]
    out += ["\nDated questions in STATUS.md:"] + [f"- {a}" for a in actions()]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pulls", action="store_true", help="print the calls to make first")
    ap.add_argument("--odds", action="store_true", help="also holding against selling now")
    ap.add_argument("--now", help="ISO time, for tests")
    a = ap.parse_args(argv)
    try:
        print(calls() if a.pulls else report(R.utc(a.now) if a.now else None, odds=a.odds))
    except ValueError as e:
        print(f"inputs missing: {e}. Pull positions and orders, then run tools/archive_pulls.py.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
