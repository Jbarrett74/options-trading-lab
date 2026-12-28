"""Reconcile Robinhood option orders, fills and positions with paper_trading/real_trades.csv.

Read-only. It reads archived tool outputs (data/archive/robinhood, written by tools/archive_pulls.py)
or JSON files you pass. It never calls the broker and never changes the ledger.

    python3 tools/reconcile.py                       # latest archived pulls
    python3 tools/reconcile.py --json                # machine-readable, includes a risk-gate snapshot fragment
    python3 tools/reconcile.py --orders o.json --positions p.json --as-of 2026-12-19T20:55:18Z
        [--equity e.json] [--history h.json] [--ledger path] [--today YYYY-MM-DD]

Status is "clean" only when no finding is blocking. Exit codes: 0 clean, 1 mismatch, 2 inputs missing.

What it checks
- every filled order: net price per spread from the leg executions, partial fills, legs that filled
  unevenly, and whether the ledger has a row for it (by order id, else by ET date, ticker, open or
  close, and price within half a cent)
- every ledger open/close row has a broker fill, and the prices agree
- broker positions against the positions implied by the fills, and against the ledger
- positions past expiry, pending exercise/assignment/expiration, shares in an option underlying
- working orders: known to the ledger, and closing orders still have a position to close
- realized P&L per closing order (FIFO on executions) against the broker's trade history and the
  ledger's pnl column (the ledger nets fees with mixed conventions, so up to $0.50 is reported, not blocked)

An option that runs past its expiry has no closing order, so it needs its own ledger row: action "expired", the structure as in
the opening row (exp and x), "order" and the first 8 signs of the OPENING order in legs, the date it expired, and the price it was
worth at the end: "0.00 credit" when worthless, money in is credit, money out is debit. Fill in pnl, it is checked. Look at the
account first. Cash or shares there mean it was not worthless.
"""
import argparse, csv, glob, gzip, json, os, re, sys
from collections import defaultdict, deque
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from risk_gate import on_outside_list  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCH = os.path.join(ROOT, "data", "archive", "robinhood")
LEDGER = os.path.join(ROOT, "paper_trading", "real_trades.csv")
RULES = os.path.join(ROOT, "paper_trading", "real_rules.json")
ET = ZoneInfo("America/New_York")
DONE = {"filled", "cancelled", "canceled", "rejected", "failed", "voided", "expired"}   # any other state can still fill
PRICE_TOL = 0.005
FEE_TOL = 0.50
PREREG_FEE = 0.04


def utc(s):
    if not s:
        return None
    s = re.sub(r"(\.\d{6})\d+", r"\1", str(s).replace("Z", "+00:00"))
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    return t.astimezone(timezone.utc) if t.tzinfo else None


def et_day(t):
    return t.astimezone(ET).date().isoformat() if t else None


def num(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def unwrap(obj, key):
    """Accept a raw tool output ({"data": {key: [...]}}), the inner dict, or a bare list."""
    if isinstance(obj, str):
        obj = json.loads(obj)
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        d = obj.get("data", obj)
        if isinstance(d, dict) and d.get("next") and key != "trades":
            raise ValueError(f"the '{key}' list has more pages: pull all of it")
        if isinstance(d, dict) and isinstance(d.get(key), list):
            return d[key]
    raise ValueError(f"no '{key}' list in input")


# Inputs that still return the whole list. Any other input filters it, and part of a list cannot be reconciled.
WHOLE = {"get_option_orders": {"account_number"}, "get_option_positions": {"account_number", "nonzero"}}


def latest_archived(tool, arch=ARCH):
    """(output_json, ts_utc) of the newest archived call of a tool, or (None, None). Filtered order and position lists are skipped."""
    for path in sorted(glob.glob(os.path.join(arch, "*.jsonl.gz")), reverse=True):
        best = None
        with gzip.open(path, "rt") as f:
            for line in f:
                r = json.loads(line)
                if tool in WHOLE and any(v not in (None, "", []) for k, v in (r.get("input") or {}).items() if k not in WHOLE[tool]):
                    continue
                if r.get("tool") == tool and (best is None or r["ts_utc"] > best["ts_utc"]):
                    best = r
        if best is not None:
            try:
                return json.loads(best["output"]), best["ts_utc"]
            except ValueError:
                return None, best["ts_utc"]
    return None, None


def archived_orders(arch=ARCH):
    """(orders, ts_utc): the newest whole order list with every later "changed since" pull laid over it. The full list was
    31,000 characters in December 2026, a pull with only updated_at_gte far less. Such a pull counts only if it starts at least
    five minutes before the time the list was last right, so no change can fall in between. Otherwise the older time stays, and
    everything that checks for stale data still refuses."""
    later = []
    for path in sorted(glob.glob(os.path.join(arch, "*.jsonl.gz")), reverse=True):
        whole = None
        with gzip.open(path, "rt") as f:
            for line in f:
                r = json.loads(line)
                if r.get("tool") != "get_option_orders":
                    continue
                used = {k for k, v in (r.get("input") or {}).items() if v not in (None, "", [])}
                if used == {"account_number", "updated_at_gte"}:
                    later.append(r)
                elif used <= WHOLE["get_option_orders"] and (whole is None or r["ts_utc"] > whole["ts_utc"]):
                    whole = r
        if whole is not None:
            break
    else:
        return None, None
    try:
        orders = {o["id"]: o for o in unwrap(whole["output"], "orders")}
    except ValueError:
        return None, whole["ts_utc"]                      # cut off or an error message: no list to work from
    as_of = whole["ts_utc"]
    for r in sorted(later, key=lambda r: r["ts_utc"]):
        start = str(r["input"]["updated_at_gte"])
        start = utc(start + "T00:00:00+00:00" if len(start) == 10 else start)
        if r["ts_utc"] <= as_of or r["input"]["account_number"] != whole["input"].get("account_number"):
            continue
        if start is None or (utc(as_of) - start).total_seconds() < 300:
            continue
        try:
            orders.update({o["id"]: o for o in unwrap(r["output"], "orders")})
        except ValueError:
            continue
        as_of = r["ts_utc"]
    return sorted(orders.values(), key=lambda o: o.get("created_at") or "", reverse=True), as_of


def load_archive_inputs(arch=ARCH):
    """(orders, positions, equity, history, as_of) from the newest archived pulls. as_of is the older
    of the orders and positions pull times. Raises ValueError when orders or positions are missing."""
    got = {t: latest_archived(t, arch) for t in ("get_option_positions", "get_equity_positions", "get_pnl_trade_history")}
    orders, orders_at = archived_orders(arch)
    if orders is None or got["get_option_positions"][0] is None:
        raise ValueError("no archived get_option_orders / get_option_positions output found")
    positions = unwrap(got["get_option_positions"][0], "positions")
    equity = unwrap(got["get_equity_positions"][0], "positions") if got["get_equity_positions"][0] else None
    history = unwrap(got["get_pnl_trade_history"][0], "trades") if got["get_pnl_trade_history"][0] else None
    return orders, positions, equity, history, min(orders_at, got["get_option_positions"][1])


# ------------------------------------------------------------------------------------- broker side
def order_effect(o):
    effects = {l.get("position_effect") for l in o.get("legs", [])}
    return effects.pop() if len(effects) == 1 else "mixed"


def order_fill(o):
    """Fill facts for one order, computed from the leg executions."""
    qty, done = num(o.get("quantity")), num(o.get("processed_quantity"))
    net, times, legs, uneven = 0.0, [], [], []
    for l in o.get("legs", []):
        ex = l.get("executions") or []
        q = sum(num(e.get("quantity")) for e in ex)
        px = sum(num(e.get("quantity")) * num(e.get("price")) for e in ex) / q if q else None
        times += [utc(e.get("timestamp")) for e in ex if utc(e.get("timestamp"))]
        ratio = int(l.get("ratio_quantity") or 1)
        if abs(q - done * ratio) > 1e-6:
            uneven.append(f"{l.get('side')} {l.get('strike_price')}{(l.get('option_type') or '?')[0].upper()} "
                          f"filled {q:g} of {done * ratio:g}")
        if px is not None:
            net += (1 if l.get("side") == "buy" else -1) * ratio * px
        legs.append(dict(option_id=l.get("option_id"), side=l.get("side"), effect=l.get("position_effect"),
                         strike=num(l.get("strike_price")), right=(l.get("option_type") or "?")[0].upper(),
                         expiry=l.get("expiration_date"), ratio=ratio, qty=q, price=px))
    return dict(id=o.get("id", ""), ticker=o.get("chain_symbol"), state=o.get("state"), qty=qty, filled=done,
                direction=o.get("direction"), limit=num(o.get("price"), None), net=round(net, 4),
                effect=order_effect(o), first=min(times) if times else None, last=max(times) if times else None,
                created=utc(o.get("created_at")), submitter=o.get("placed_agent") or "not found",
                tif=o.get("time_in_force"), premium=num(o.get("processed_premium"), None), legs=legs, uneven=uneven,
                partial=0 < done < qty)


def describe_fill(f):
    legs = " / ".join(f"{l['side']} {l['strike']:g}{l['right']} @{l['price']:.2f}" for l in f["legs"] if l["price"] is not None)
    kind = "debit" if f["net"] > 0 else "credit"
    return (f"{et_day(f['first'])} {f['ticker']} {f['effect']} {legs} = {abs(f['net']):.2f} {kind} x{f['filled']:g} "
            f"(order {f['id'][:8]}, {f['submitter']}, {f['tif']})")


def realized_by_order(fills):
    """FIFO realized P&L per closing order from executions. Returns (rows, unmatched_closes, open_lots)."""
    lots = defaultdict(deque)
    rows, unmatched = [], []
    for f in sorted(fills, key=lambda f: f["first"] or f["created"]):
        if f["effect"] not in ("open", "close"):
            unmatched.append(f"order {f['id'][:8]} mixes opening and closing legs")
            continue
        pnl, n_legs, matched = 0.0, 0, True
        for l in f["legs"]:
            if not l["qty"]:
                continue
            n_legs += l["ratio"]
            if f["effect"] == "open":
                lots[l["option_id"]].append([l["qty"], l["price"], "long" if l["side"] == "buy" else "short", f["id"]])
                continue
            q = l["qty"]
            while q > 1e-9 and lots[l["option_id"]]:
                lot = lots[l["option_id"]][0]
                take = min(q, lot[0])
                pnl += ((l["price"] - lot[1]) if lot[2] == "long" else (lot[1] - l["price"])) * take * 100
                lot[0] -= take
                q -= take
                if lot[0] <= 1e-9:
                    lots[l["option_id"]].popleft()
            if q > 1e-9:
                matched = False
                unmatched.append(f"order {f['id'][:8]} closes {q:g} {f['ticker']} {l['strike']:g}{l['right']} "
                                 f"with no opening fill in the history")
        if f["effect"] == "close" and matched:
            fees = PREREG_FEE * n_legs * f["filled"] * (1 if f.get("expired") else 2)
            rows.append(dict(closed_at=f["last"].isoformat().replace("+00:00", "Z"), ticker=f["ticker"], expired=bool(f.get("expired")),
                             order=f["id"][:8], pnl_gross=round(pnl, 2), pnl_after_prereg_fees=round(pnl - fees, 2)))
    open_lots = {k: list(v) for k, v in lots.items() if v}
    return rows, unmatched, open_lots


# ------------------------------------------------------------------------------------- ledger side
def read_ledger(path=LEDGER):
    rows = []
    with open(path, newline="") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            text = " ".join(str(r.get(k) or "") for k in ("legs", "reason"))
            m = re.match(r"\s*([0-9]*\.?[0-9]+)\s*(debit|credit)", r.get("price") or "")
            e = re.search(r"exp (\d{4}-\d{2}-\d{2})", r.get("structure") or "")
            q = re.search(r"\bx(\d+)\b", r.get("structure") or "")
            oid = re.search(r"\border ([0-9a-f]{8})\b", text)
            lim = re.search(r"\blimit ([0-9]*\.?[0-9]+)", r.get("legs") or "")
            rows.append(dict(line=i, date=r.get("date"), ticker=r.get("ticker"), action=r.get("action"),
                             price=float(m.group(1)) if m else None, kind=m.group(2) if m else None,
                             expiry=e.group(1) if e else None, qty=int(q.group(1)) if q else None,
                             order=oid.group(1) if oid else None, pnl=num(r.get("pnl"), None),
                             structure=r.get("structure"), limit=float(lim.group(1)) if lim else None,
                             cancelled=bool(oid and re.search(rf"\border {oid.group(1)}\)?,? (?:(?:was|has been|is|then|later|which|I|Claude) ){{0,2}}cancell?ed\b", text))))
    return rows


def expired_fill(r, fills, holding, today):
    """A ledger row "expired" as a closing order, because Robinhood has none for it: (fill, None), or (None, what is wrong with it)."""
    f = next((f for f in fills if f["effect"] == "open" and r["order"] and f["id"].startswith(r["order"])), None)
    if not f or r["price"] is None:
        return None, "needs the id of the opening order and a price such as 0.00 credit"
    exp, qty = f["legs"][0]["expiry"], r["qty"] or f["filled"]
    if date.fromisoformat(exp) >= today or any(l["option_id"] in holding for l in f["legs"]):
        return None, "has not expired yet, or the account still holds it"
    if r["date"] != exp:
        return None, f"needs the date it expired, {exp}"
    wide = abs(f["legs"][0]["strike"] - f["legs"][1]["strike"]) if len(f["legs"]) == 2 else None
    if r["price"] and r["kind"] != ("credit" if f["net"] > 0 else "debit"):
        return None, "needs credit behind the price for a trade that was bought, debit for one that was sold"
    if wide and r["price"] > wide:
        return None, f"cannot be worth more than the {wide:g} between its strikes"
    if r["pnl"] is None:
        return None, "needs its profit or loss in pnl"
    end = datetime.fromisoformat(f"{exp}T16:00:00").replace(tzinfo=ET).astimezone(timezone.utc)
    worth = next((l["option_id"] for l in f["legs"] if l["side"] == ("buy" if r["kind"] == "credit" else "sell")), None)
    legs = [dict(l, side="sell" if l["side"] == "buy" else "buy", effect="close", qty=qty * l["ratio"], price=r["price"] if l["option_id"] == worth else 0.0) for l in f["legs"]]
    return dict(f, effect="close", state="filled", filled=qty, first=end, last=end, legs=legs, expired=True), None


# ------------------------------------------------------------------------------------- reconcile
def reconcile(orders, positions, ledger_rows, equity=None, history=None, today=None, rules=None):
    today = today or datetime.now(ET).date()
    findings = []

    def add(sev, code, msg, evidence=""):
        findings.append(dict(severity=sev, code=code, message=msg, evidence=evidence))

    fills_all = [order_fill(o) for o in orders]
    fills = [f for f in fills_all if f["filled"] > 0]
    working = [f for f in fills_all if f["state"] not in DONE]

    # 1. fills: uneven legs, partial fills, premium cross-check
    for f in fills:
        if f["uneven"]:
            add("block", "uneven_leg_fill", f"legs filled unevenly: {'; '.join(f['uneven'])}", describe_fill(f))
        if f["partial"]:
            add("warn", "partial_fill", f"order filled {f['filled']:g} of {f['qty']:g} (state {f['state']})", describe_fill(f))
        if f["premium"] is not None and abs(f["premium"] - abs(f["net"]) * 100 * f["filled"]) > 1.0:
            add("info", "premium_differs", f"processed_premium {f['premium']:.2f} vs executions "
                f"{abs(f['net']) * 100 * f['filled']:.2f}", describe_fill(f))

    # 2. ledger rows <-> broker fills
    used = set()
    trade_rows = [r for r in ledger_rows if r["action"] in ("open", "close")]
    for r in trade_rows:
        cands = [f for f in fills if f["ticker"] == r["ticker"] and f["effect"] == r["action"]]
        if r["order"]:
            hit = [f for f in cands if f["id"].startswith(r["order"])]
            if not hit:
                add("block", "ledger_order_not_found", f"ledger line {r['line']} cites order {r['order']}, "
                    f"no filled {r['action']} order with that id at the broker", f"{r['date']} {r['ticker']}")
                continue
        else:
            hit = [f for f in cands if et_day(f["first"]) == r["date"] and f["id"] not in used
                   and r["price"] is not None and abs(abs(f["net"]) - r["price"]) <= PRICE_TOL]
            if len(hit) != 1:
                add("block", "ledger_row_unmatched", f"ledger line {r['line']} ({r['date']} {r['ticker']} {r['action']} "
                    f"{r['price']}) matches {len(hit)} broker fills", "")
                continue
        f = hit[0]
        if f["id"] in used:
            add("block", "ledger_duplicate_row", f"ledger line {r['line']} counts order {f['id'][:8]} a second time", describe_fill(f))
        used.add(f["id"])
        if r["price"] is None or abs(abs(f["net"]) - r["price"]) > PRICE_TOL:
            add("block", "price_mismatch", f"ledger line {r['line']} price {r['price']} vs executions {abs(f['net']):.2f}",
                describe_fill(f))
        if et_day(f["first"]) != r["date"]:
            add("block", "date_mismatch", f"ledger line {r['line']} date {r['date']} vs fill {et_day(f['first'])}",
                describe_fill(f))
        if r["qty"] is not None and r["qty"] != f["filled"]:
            add("block", "qty_mismatch", f"ledger line {r['line']} x{r['qty']} vs filled {f['filled']:g}", describe_fill(f))
    for f in fills:
        if f["id"] not in used:
            add("block", "fill_missing_from_ledger", "broker fill has no ledger row", describe_fill(f))
    holding, ran_out = {p.get("option_id") for p in positions if num(p.get("quantity")) > 0}, []
    for r in (r for r in ledger_rows if r["action"] == "expired"):
        f, wrong = expired_fill(r, fills, holding, today)
        if wrong:
            add("block", "expired_row_wrong", f"ledger line {r['line']} (expired) {wrong}")
        else:
            fills = fills + [f]
            ran_out.append(r)

    # 3. working orders
    tp_rows = {r["order"]: r for r in ledger_rows if r["action"] not in ("open", "close", "expired") and r["order"]}
    for oid, r in tp_rows.items():
        o = [f for f in fills_all if f["id"].startswith(oid)]
        if not o:
            add("block", "ledger_working_order_missing", f"ledger line {r['line']} lists order {oid}, not found at the broker")
        elif r.get("cancelled"):
            if o[0]["state"] not in DONE:
                add("block", "ledger_says_cancelled", f"ledger line {r['line']} says order {oid} was cancelled, the broker shows it {o[0]['state']}")
        elif o[0]["state"] in DONE:
            add("warn", "ledger_working_order_done", f"ledger line {r['line']} lists order {oid} as working; "
                f"broker state is {o[0]['state']} (filled {o[0]['filled']:g}): update the ledger")
        elif r.get("limit") is not None and o[0]["limit"] is not None and abs(r["limit"] - o[0]["limit"]) > PRICE_TOL:
            add("block", "working_order_price_mismatch", f"ledger line {r['line']} has order {oid} at {r['limit']:g}, the broker at {o[0]['limit']:g}")
    for w in working:
        if not any(w["id"].startswith(k) for k in tp_rows):
            add("block", "working_order_not_in_ledger", f"working {w['effect']} order {w['id'][:8]} {w['ticker']} "
                f"limit {w['limit']} {w['direction']} {w['tif']} is not in the ledger")
        if w["effect"] == "close":
            gone = [l for l in w["legs"] if l["option_id"] not in holding]
            if gone:
                add("block", "orphan_closing_order", f"working close order {w['id'][:8]} refers to "
                    f"{len(gone)} leg(s) with no open position")

    # 4. positions vs fills, expiry, assignment
    expected = defaultdict(float)
    for f in fills:
        for l in f["legs"]:
            s = l["qty"] * (1 if l["side"] == "buy" else -1)
            expected[l["option_id"]] += s
    held = {}
    for p in positions:
        q = num(p.get("quantity"))
        held[p.get("option_id")] = q if p.get("type") == "long" else -q
        exp = p.get("expiration_date")
        tag = f"{p.get('chain_symbol')} {exp} {p.get('type')} x{q:g} ({str(p.get('option_id'))[:8]})"
        if exp and date.fromisoformat(exp) < today:
            add("block", "past_expiry_position", "position past expiry is still listed", tag)
        elif exp and p.get("type") == "short" and (date.fromisoformat(exp) - today).days <= 2:
            add("warn", "short_leg_near_expiry", "short leg expires within 2 days: assignment risk", tag)
        for k in ("pending_exercise_quantity", "pending_assignment_quantity", "pending_expiration_quantity"):
            if num(p.get(k)) > 0:
                add("block", k, f"{k.replace('_', ' ')} {num(p.get(k)):g}", tag)
    for oid in set(expected) | set(held):
        e, h = round(expected.get(oid, 0.0), 6), round(held.get(oid, 0.0), 6)
        if abs(e - h) > 1e-6:
            leg = next((l for f in fills for l in f["legs"] if l["option_id"] == oid), None)
            exp = leg["expiry"] if leg else None
            gone_by_expiry = exp and date.fromisoformat(exp) < today and h == 0
            add("block", "expired_or_assigned" if gone_by_expiry else "position_mismatch",
                f"fills imply {e:+g}, broker holds {h:+g}" + (
                    " after expiry: expired, exercised or assigned without a closing order" if gone_by_expiry else ""),
                f"option {str(oid)[:8]} {leg['strike']:g}{leg['right']} exp {exp}" if leg else f"option {str(oid)[:8]}")
    underlyings = {f["ticker"] for f in fills_all} | {p.get("chain_symbol") for p in positions}
    for e in equity or []:
        sym = e.get("symbol") or e.get("chain_symbol")
        if sym in underlyings and num(e.get("quantity")) != 0:
            add("block", "shares_in_underlying", f"{num(e.get('quantity')):g} shares of {sym}: check for assignment or exercise")

    # 5. ledger positions vs broker positions (by ticker and expiry)
    led_open = defaultdict(int)
    for r in sorted(trade_rows + ran_out, key=lambda r: (r["date"], r["line"])):
        key = (r["ticker"], r["expiry"])
        led_open[key] += (r["qty"] or 1) * (1 if r["action"] == "open" else -1)
    for key, n in led_open.items():
        if n < 0:
            add("block", "ledger_close_without_open", f"ledger closes {key[0]} exp {key[1]} with no ledger open row")
    broker_keys = {(p.get("chain_symbol"), p.get("expiration_date")) for p in positions if num(p.get("quantity")) > 0}
    for key in broker_keys:
        if led_open.get(key, 0) <= 0:
            add("block", "position_not_in_ledger", f"broker holds {key[0]} exp {key[1]}, ledger shows it closed or absent")
    for key, n in led_open.items():
        if n > 0 and key not in broker_keys:
            add("block", "ledger_open_not_at_broker", f"ledger shows {key[0]} exp {key[1]} open, broker has no position")

    # 6. realized P&L
    closed, unmatched, lots = realized_by_order(fills)
    for u in unmatched:
        add("warn", "close_without_open_fill", u)
    hist = list(history or [])
    for c in closed:
        ct = utc(c["closed_at"])
        h = [x for x in hist if x.get("symbol") == c["ticker"] and utc(x.get("timestamp"))
             and abs((utc(x["timestamp"]) - ct).total_seconds()) <= 120]
        if c["expired"]:                                          # Robinhood may list the expiry itself, or a sale the order list missed
            start = min(f["first"] for f in fills if f["effect"] == "open" and f["id"].startswith(c["order"]))
            sold = [f["last"] for f in fills if f["effect"] == "close" and not f.get("expired")]
            other = [x for x in hist if x.get("symbol") == c["ticker"] and utc(x.get("timestamp")) and start < utc(x["timestamp"])
                     and not any(abs((utc(x["timestamp"]) - t).total_seconds()) <= 120 for t in sold)]
            gains = [num(x.get("realized_gain")) for x in other]
            if gains and not any(abs(g - c["pnl_gross"]) <= 1.0 for g in gains + [sum(gains)]):
                add("block", "realized_mismatch", f"{c['ticker']} is in the ledger as expired with {c['pnl_gross']:+.2f}, broker history shows "
                    f"{gains[0]:+.2f} on {et_day(utc(other[0]['timestamp']))}")
        elif hist and not h:
            add("warn", "realized_not_in_broker_history", f"{c['ticker']} close {c['closed_at']} (order {c['order']}) "
                f"not found in broker trade history")
        elif h and abs(num(h[0].get("realized_gain")) - c["pnl_gross"]) > 1.0:
            add("block", "realized_mismatch", f"{c['ticker']} order {c['order']}: executions give {c['pnl_gross']:+.2f}, "
                f"broker history {num(h[0].get('realized_gain')):+.2f}")
        lr = [r for r in ran_out if c["order"].startswith(r["order"])] if c["expired"] else \
             [r for r in trade_rows if r["action"] == "close" and r["order"] and c["order"].startswith(r["order"])] or \
             [r for r in trade_rows if r["action"] == "close" and r["ticker"] == c["ticker"] and r["date"] == et_day(ct)]
        if lr and lr[0]["pnl"] is not None:
            d = lr[0]["pnl"] - c["pnl_gross"]
            if abs(d) > FEE_TOL:
                add("block", "ledger_pnl_mismatch", f"ledger line {lr[0]['line']} pnl {lr[0]['pnl']:+.2f} vs "
                    f"executions {c['pnl_gross']:+.2f}")
            elif abs(d) > 1e-6:
                add("info", "ledger_fee_netting", f"ledger line {lr[0]['line']} nets ${-d:.2f} of fees from "
                    f"{c['pnl_gross']:+.2f}")

    # 7. snapshot fragment for tools/risk_gate.py
    outside = (rules or {}).get("sleeves", {}).get("small", {}).get("outside_count", [])
    frag_pos = []
    # One item per opening order, so two trades on the same ticker and expiry stay separate. Whatever does not
    # match an opening order whole (partial closes, the same contract bought twice) is grouped by ticker and expiry.
    left = {p.get("option_id"): p for p in positions if num(p.get("quantity")) > 0}
    groups = []
    for f in sorted((f for f in fills if f["effect"] == "open"), key=lambda f: f["first"] or f["created"], reverse=True):
        if len({l["expiry"] for l in f["legs"]}) == 1 and all(
                l["option_id"] in left and num(left[l["option_id"]].get("quantity")) == l["qty"]
                and left[l["option_id"]].get("type") == ("long" if l["side"] == "buy" else "short") for l in f["legs"]):
            groups.append(((f["ticker"], f["legs"][0]["expiry"]), [left.pop(l["option_id"]) for l in f["legs"]]))
    rest = defaultdict(list)
    for p in left.values():
        rest[(p.get("chain_symbol"), p.get("expiration_date"))].append(p)
    groups += list(rest.items())
    leg_info = {l["option_id"]: l for f in fills for l in f["legs"]}
    for (tk, exp), ps in groups:
        legs, debit, qtys, ok = [], 0.0, set(), True
        for p in ps:
            li = leg_info.get(p.get("option_id"))
            if not li:
                ok = False
                continue
            legs.append(dict(right=li["right"], strike=li["strike"], side=p.get("type")))
            ok = ok and num(p.get("average_price"), None) is not None     # no price, no risk figure: the gate then fails
            debit += num(p.get("average_price")) / 100
            qtys.add(num(p.get("quantity")))
        item = dict(id=f"{tk} {exp} " + "/".join(f"{l['strike']:g}" for l in legs), ticker=tk, expiry=exp)
        n = len({x[3] for p in ps for x in lots.get(p.get("option_id"), [])})
        if n > 1:
            item["trades"] = n        # the same contract bought in n separate orders is n trades
        if ok and len(qtys) == 1:
            item.update(legs=legs, qty=int(qtys.pop()), net_debit=round(debit, 4))
        if on_outside_list(item, outside):
            item["sleeve"] = "legacy"
        elif ok and outside:
            item["sleeve"] = "small"   # every open trade not on the outside list counts against the small-trade limit
        frag_pos.append(item)
    frag_orders = [dict(id=w["id"][:8], ticker=w["ticker"], effect=w["effect"], sleeve="small", qty=int(w["qty"]), left=int(w["qty"] - w["filled"]),
                        direction=w["direction"], limit=w["limit"], expiry=w["legs"][0]["expiry"] if w["legs"] else None,
                        legs=[dict(right=l["right"], strike=l["strike"], side="long" if l["side"] == "buy" else "short")
                              for l in w["legs"]]) for w in working]
    units = defaultdict(float)                                    # open trades by ticker and expiry, counted in the orders that opened them
    for f in fills:
        rest = [sum(q for q, _, _, order in lots.get(l["option_id"], []) if order == f["id"]) / l["ratio"] for l in f["legs"]] if f["effect"] == "open" else []
        if any(rest):
            units[(f["ticker"], f["legs"][0]["expiry"])] += min(x for x in rest if x > 0)
    for key in broker_keys:                                       # how many the ledger has open against how many the fills leave open
        if led_open.get(key, 0) > 0 and units[key] and abs(units[key] - led_open[key]) > 1e-6:
            add("block", "position_qty_mismatch", f"ledger has {led_open[key]} of {key[0]} exp {key[1]} open, the broker holds {units[key]:g}")
    blocking = [x for x in findings if x["severity"] == "block"]
    # trades that ran past expiry with no closing order: not in closed_trades, because the result is not known from the fills
    past = {}
    for oid, xs in lots.items():
        l = leg_info[oid]
        if l["expiry"] and date.fromisoformat(l["expiry"]) < today and not held.get(oid):
            for q, price, side, order in xs:
                t = past.setdefault(order, dict(order=order, expiry=l["expiry"], cost=0.0, ticker=next(f["ticker"] for f in fills if f["id"] == order)))
                t["cost"] = round(t["cost"] + (price if side == "long" else -price) * q * 100, 2)
    return dict(status="clean" if not blocking else "mismatch", findings=findings, expired=list(past.values()),
                closed_trades=[dict(closed_at=c["closed_at"], ticker=c["ticker"], pnl=c["pnl_after_prereg_fees"],
                                    pnl_gross=c["pnl_gross"], order=c["order"]) for c in closed],
                numbers=dict(filled_orders=len(fills), working_orders=len(working), ledger_rows=len(ledger_rows),
                             realized_gross=round(sum(c["pnl_gross"] for c in closed), 2),
                             realized_after_prereg_fees=round(sum(c["pnl_after_prereg_fees"] for c in closed), 2),
                             blocking=len(blocking)),
                snapshot_fragment=dict(positions=frag_pos, working_orders=frag_orders))


def to_markdown(out, as_of):
    lines = [f"Reconciliation: {out['status'].upper()} (broker data as of {as_of or 'not found'})", ""]
    n = out["numbers"]
    lines.append(f"Filled orders {n['filled_orders']}, working orders {n['working_orders']}, ledger rows {n['ledger_rows']}, "
                 f"realized from executions {n['realized_gross']:+.2f} gross, {n['realized_after_prereg_fees']:+.2f} "
                 f"after $0.04 per contract per leg each way.")
    for sev in ("block", "warn", "info"):
        xs = [x for x in out["findings"] if x["severity"] == sev]
        if xs:
            lines += ["", f"{sev.upper()} ({len(xs)})"]
            lines += [f"- {x['code']}: {x['message']}" + (f" [{x['evidence']}]" if x["evidence"] else "") for x in xs]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--orders"); ap.add_argument("--positions"); ap.add_argument("--equity"); ap.add_argument("--history")
    ap.add_argument("--as-of", help="time of the broker pull (ISO with offset), required with file inputs")
    ap.add_argument("--ledger", default=LEDGER); ap.add_argument("--rules", default=RULES)
    ap.add_argument("--today"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.orders or a.positions:
            if not (a.orders and a.positions):
                raise ValueError("--orders and --positions go together")
            load = lambda p, k: unwrap(json.load(open(p)), k) if p else None
            orders, positions = load(a.orders, "orders"), load(a.positions, "positions")
            equity, history = load(a.equity, "positions"), load(a.history, "trades")
            as_of = a.as_of if utc(a.as_of) else None
        else:
            orders, positions, equity, history, as_of = load_archive_inputs()
        ledger = read_ledger(a.ledger)
        rules = json.load(open(a.rules)) if os.path.exists(a.rules) else None
    except (OSError, ValueError) as e:
        print(f"inputs missing: {e}", file=sys.stderr)
        return 2
    today = date.fromisoformat(a.today) if a.today else None
    out = reconcile(orders, positions, ledger, equity, history, today, rules)
    out["as_of"] = utc(as_of).isoformat().replace("+00:00", "Z") if utc(as_of) else None
    out["snapshot_fragment"]["reconciliation"] = dict(status=out["status"], as_of=out["as_of"])
    out["snapshot_fragment"]["closed_trades"] = out["closed_trades"]
    print(json.dumps(out, indent=2) if a.json else to_markdown(out, out["as_of"]))
    return 0 if out["status"] == "clean" else 1


if __name__ == "__main__":
    sys.exit(main())
