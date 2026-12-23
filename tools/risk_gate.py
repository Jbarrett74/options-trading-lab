"""Fail-closed risk gate for real-money option proposals (account ending 8530).

Run it on every real proposal, and again right before any order is placed:

    python3 tools/risk_gate.py --snapshot snap.json --proposal prop.json

It reads the rules from paper_trading/real_rules.json and returns PASS, DRAFT or FAIL with every
reason. It never talks to the broker and never places anything. The caller fills the snapshot from
fresh read-only pulls (positions, working orders, closed trades, quotes) and a clean reconciliation
(tools/reconcile.py). Missing, stale or malformed inputs are a FAIL, never a skip.

Stages
- draft: quotes and snapshot may be old (weekend work). Result is DRAFT at best, never PASS.
- propose: quotes at most 15 minutes old, market open. PASS means the proposal may be shown to the user.
- place: quotes at most 60 seconds old, market open, and the user's approval recorded with the exact
  order text. PASS is still not approval: CLAUDE.md requires the user's explicit yes for each order.

Exit codes: 0 PASS, 1 FAIL, 3 DRAFT.

prop.json, one bought call or put ("earnings" is the next report date, or "none" for a fund, and may be left out only on
SPY, QQQ and IWM. "stage" is one of the three above):
{"id": "IDEA-NU-13.5C-20270115", "sleeve": "small", "ticker": "NU", "expiry": "2027-01-15", "qty": 1, "direction": "debit",
 "limit": 0.38, "take_profit": 0.57, "time_stop": "2027-01-12T15:00:00-05:00", "earnings": "2027-02-24", "stage": "propose",
 "legs": [{"right": "C", "side": "long", "strike": 13.5, "ratio": 1, "expiry": "2027-01-15", "instrument_id": "..."}]}
"""
import argparse, copy, csv, glob, json, math, os, re, sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES_PATH = os.path.join(ROOT, "paper_trading", "real_rules.json")
REGISTRY_GLOBS = ["desk/registry.csv", "desk/results/*_registry.csv"]
ET = ZoneInfo("America/New_York")
STAGES = ("draft", "propose", "place")
SKEW = 60     # seconds a time may run ahead of our clock before it counts as bad data
NO_WORDS = re.compile(r"\b(no|not|nope|nah|never|don['\u2019]?t|stop|wait|cancel|skip|hold (off|on))\b", re.I)
OUTSIDE = re.compile(r"(\w+) (\d{4}-\d{2}-\d{2}) ([\d./]+) (put|call)")
OVERRIDABLE = {"sleeves.small.max_loss", "sleeves.small.max_open", "sleeves.small.take_profit_pct",
               "sleeves.small.requires_time_stop"}


# ----------------------------------------------------------------------------------------- helpers
def parse_time(s):
    """ISO time to aware UTC datetime. Accepts Z, offsets and 9-digit fractions. None if unusable."""
    if not isinstance(s, str) or not s:
        return None
    s = s.strip().replace("Z", "+00:00")
    s = re.sub(r"(\.\d{6})\d+", r"\1", s)
    try:
        t = datetime.fromisoformat(s)
    except ValueError:
        return None
    if t.tzinfo is None:
        return None
    return t.astimezone(timezone.utc)


def parse_day(s):
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def as_num(v):
    """A finite number, also from text such as "0.35". None for anything else."""
    if isinstance(v, bool):
        return None
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def too_old(t, now, limit):
    """True when a time is more than limit seconds ago, or in the future (bad data)."""
    return not -SKEW <= (now - t).total_seconds() <= float(limit)


def on_outside_list(item, outside):
    """True when an open trade is one that outside_count names: same ticker, expiry, strikes and type, one contract, bought once."""
    legs = item.get("legs") or []
    if item.get("qty") != 1 or item.get("trades", 1) != 1:
        return False
    for o in outside:
        m = OUTSIDE.match(o)
        if m and (item.get("ticker"), item.get("expiry")) == m.group(1, 2) and {l["right"] for l in legs} == {m.group(4)[0].upper()} \
                and sorted(float(l["strike"]) for l in legs) == sorted(float(x) for x in m.group(3).split("/")):
            return True
    return False


def load_rules(path=RULES_PATH):
    with open(path) as f:
        return json.load(f)


def get_path(d, dotted):
    for k in dotted.split("."):
        d = d[k]
    return d


def set_path(d, dotted, value):
    keys = dotted.split(".")
    for k in keys[:-1]:
        d = d[k]
    d[keys[-1]] = value


def apply_overrides(rules, proposal, root=ROOT):
    """Apply overrides recorded for this proposal. An override counts only if its id is also written in
    the file named by recorded_in (normally paper_trading/real_rules.md). Returns (rules, applied, problems)."""
    eff = copy.deepcopy(rules)
    applied, problems = [], []
    for o in rules.get("overrides", []):
        if o.get("proposal_id") != proposal.get("id"):
            continue
        oid, path, rec = o.get("id"), o.get("path"), o.get("recorded_in")
        if not oid or path not in OVERRIDABLE or not rec or not o.get("approved_quote") or not o.get("approved_at"):
            problems.append(f"override {oid!r} is incomplete or targets a rule that cannot be overridden ({path})")
            continue
        try:
            with open(os.path.join(root, rec)) as f:
                if oid not in f.read():
                    problems.append(f"override {oid} is not written in {rec}")
                    continue
        except OSError:
            problems.append(f"override {oid}: {rec} not found")
            continue
        if path == "sleeves.small.max_loss" and float(o["value"]) > rules["per_trade_max_loss"]:
            problems.append(f"override {oid} would exceed the ${rules['per_trade_max_loss']:.0f} per-trade limit")
            continue
        set_path(eff, path, o["value"])
        applied.append(f"{oid}: {path} {get_path(rules, path)} -> {o['value']} (user {o['approved_at']}: \"{o['approved_quote']}\")")
    return eff, applied, problems


def leg_sign(leg):
    return 1 if leg.get("side") == "long" else -1


def payoff(legs, S):
    """Net intrinsic value per share at expiry."""
    v = 0.0
    for l in legs:
        k = float(l["strike"])
        intr = max(S - k, 0.0) if l["right"] == "C" else max(k - S, 0.0)
        v += leg_sign(l) * int(l.get("ratio", 1)) * intr
    return v


def structure_risk(legs, net_debit, qty, fee_per_leg):
    """(max_loss_dollars, bounded, entry_fees). net_debit per share, negative for a credit.
    Exact for same-expiry structures held to expiry; fees are entry fees on every leg."""
    fees = fee_per_leg * sum(int(l.get("ratio", 1)) for l in legs) * qty
    call_slope = sum(leg_sign(l) * int(l.get("ratio", 1)) for l in legs if l["right"] == "C")
    strikes = sorted(float(l["strike"]) for l in legs)
    pts = [0.0] + strikes + [strikes[-1] * 2 + 1]
    pnl = [qty * 100 * (payoff(legs, s) - net_debit) - fees for s in pts]
    worst = min(pnl)
    return (max(0.0, -worst), call_slope >= 0, fees)


def describe_order(p):
    """Canonical order text the user must have approved (place stage)."""
    parts = []
    for l in p["legs"]:
        k = float(l["strike"])
        ks = f"{k:g}"
        parts.append(f"{'BUY' if l['side'] == 'long' else 'SELL'} {int(l.get('ratio', 1)) * int(p['qty'])} "
                     f"{p['ticker']} {p['expiry']} {ks}{l['right']}")
    return " / ".join(parts) + f", {p['direction']} limit {float(p['limit']):.2f}"


def market_status(now_utc):
    """('open'|'closed'|'unknown', detail). Uses the NYSE calendar from pandas_market_calendars."""
    try:
        import pandas as pd
        import pandas_market_calendars as mcal
    except Exception as e:  # missing library means we cannot tell: fail closed upstream
        return "unknown", f"market calendar unavailable ({type(e).__name__})"
    d = now_utc.astimezone(ET).date()
    sched = mcal.get_calendar("NYSE").schedule(start_date=d.isoformat(), end_date=d.isoformat())
    if sched.empty:
        return "closed", f"{d} is not a trading day"
    o = sched.iloc[0]["market_open"].to_pydatetime()
    c = sched.iloc[0]["market_close"].to_pydatetime()
    if o <= now_utc < c:
        return "open", f"regular session {o.astimezone(ET):%H:%M}-{c.astimezone(ET):%H:%M} ET"
    return "closed", f"outside regular session {o.astimezone(ET):%H:%M}-{c.astimezone(ET):%H:%M} ET"


def registry_pass(strategy_id, root=ROOT):
    """Only a verdict of exactly PASS counts. "pass step 1", "pass gate 8" and the like are parts of the bar, not the bar."""
    for g in REGISTRY_GLOBS:
        for path in glob.glob(os.path.join(root, g)):
            with open(path, newline="") as f:
                for r in csv.DictReader(f):
                    v = (r.get("verdict") or "").strip().lower()
                    if r.get("variant") == strategy_id and v == "pass":
                        return True
    return False


def position_risk(pos, fee_per_leg):
    """Max loss of an open position or working opening order. None when it cannot be computed, or when it comes out
    at no more than the fees, which means a price is missing or wrong: every trade here can lose something."""
    try:
        legs, qty = pos["legs"], int(pos["qty"])
        debit = as_num(pos["net_debit"]) if "net_debit" in pos else (
            as_num(pos["limit"]) * {"debit": 1, "credit": -1}[pos.get("direction")])
        ml, bounded, fees = structure_risk(legs, debit, qty, fee_per_leg)
        if not bounded:
            return math.inf
        return ml if qty >= 1 and math.isfinite(ml) and ml > fees + 1e-9 else None
    except (KeyError, TypeError, ValueError):
        v = as_num(pos.get("max_loss")) if isinstance(pos, dict) else None
        return v if v and v > 0 else None


def other_ticker_problems(tk, expiry, legs, snapshot, rule, now):
    """Why a ticker off the standing list may not trade. It must be big and heavily traded, and so must
    the option. Missing or old facts count as a problem."""
    out, days = [], float(rule["max_age_days"])

    def old(t):
        t = parse_time(t)
        return t is None or too_old(t, now, days * 86400)

    if len(legs) != 1 or legs[0].get("side") != "long":
        out.append(f"{tk}: only one bought call or put is allowed on a ticker off the standing list")
    f = (snapshot.get("fundamentals") or {}).get(tk) or {}
    day = parse_day(f.get("market_date"))                     # the day the figures are for, not the day they were pulled
    if old(f.get("as_of")) or day is None or not 0 <= (now.astimezone(ET).date() - day).days <= days:
        out.append(f"size and volume of {tk} missing or not from the last {days:g} days: pull get_equity_fundamentals")
    else:
        for key, floor, what in (("market_cap", "min_size", "size in dollars"),
                                 ("average_volume", "min_avg_daily_shares", "average daily shares")):
            v = as_num(f.get(key))
            if v is None:
                out.append(f"{tk} {what} not found")
            elif v < float(rule[floor]):
                out.append(f"{tk} {what} {v:,.0f} is under {float(rule[floor]):,.0f}")
    for l in legs:
        name = f"{l['right']}{float(l['strike']):g}"
        q = (snapshot.get("quotes") or {}).get(l.get("instrument_id", "")) or {}
        bid, ask, oi = (as_num(q.get(k)) for k in ("bid", "ask", "open_interest"))
        if bid is None or ask is None or bid + ask <= 0:
            out.append(f"no usable bid/ask on {name}")
        else:
            gap = (ask - bid) / ((ask + bid) / 2) * 100
            if gap > float(rule["max_option_gap_pct"]) + 1e-9:
                out.append(f"bid/ask gap on {name} is {gap:.1f}%, limit {float(rule['max_option_gap_pct']):g}%")
        if oi is None or old(q.get("open_interest_at")):
            out.append(f"open interest missing or old for {name}: pull get_option_quotes")
        elif oi < float(rule["min_open_interest"]):
            out.append(f"open interest on {name} is {oi:.0f}, under {float(rule['min_open_interest']):.0f}")
    return out


def earnings_problem(proposal, now):
    """Why the next earnings day blocks this trade, or None. Off the standing list the proposal must name the day, or "none" for a fund."""
    e = proposal.get("earnings")
    if e == "none":
        return None
    day, stop = parse_day(e), parse_time(proposal.get("time_stop"))
    if day is None:
        return 'next earnings day not given: put a date in "earnings", or "none" for a fund'
    if day < now.astimezone(ET).date():
        return f"earnings day {day} is in the past: look up the next one"
    if stop is None or day <= stop.astimezone(ET).date():
        return f"earnings on {day}, on or before the last sale day"
    return None


def contract_mismatches(tk, expiry, legs, snapshot):
    """Legs whose contract id is known to belong to a different option than the proposal says."""
    out = []
    for l in legs:
        c = (snapshot.get("contracts") or {}).get(l.get("instrument_id", ""))
        if not c:
            continue
        got = (c.get("symbol"), str(c.get("expiry")), c.get("right"), c.get("strike"))
        want = (tk, str(expiry), l["right"], float(l["strike"]))
        if got != want:
            out.append(f"contract id of {l['right']}{l['strike']} belongs to {got}, not {want}")
    return out


# ----------------------------------------------------------------------------------------- the gate
def check_proposal(proposal, snapshot, rules, now=None, root=ROOT):
    now = now or datetime.now(timezone.utc)
    reasons, warnings, numbers = [], [], {}

    def fail(msg):
        reasons.append(msg)

    # 0. inputs exist
    if not isinstance(rules, dict) or "per_trade_max_loss" not in rules:
        return dict(result="FAIL", reasons=["rules missing or malformed"], warnings=[], numbers={}, overrides=[])
    if not isinstance(proposal, dict):
        return dict(result="FAIL", reasons=["proposal missing"], warnings=[], numbers={}, overrides=[])
    if not isinstance(snapshot, dict):
        return dict(result="FAIL", reasons=["broker snapshot missing"], warnings=[], numbers={}, overrides=[])
    stage = proposal.get("stage")
    if stage not in STAGES:
        fail(f"stage must be one of {STAGES}, got {stage!r}")
        stage = "place"   # judge an unknown stage by the strictest standard
    eff, applied, oproblems = apply_overrides(rules, proposal, root)
    for p in oproblems:
        fail(p)
    fee = float(eff.get("fee_per_contract_per_leg", 0.04))
    fresh = eff.get("freshness_seconds", {})

    # 1. the structure
    need = ["id", "sleeve", "ticker", "expiry", "qty", "direction", "limit", "legs"]
    missing = [k for k in need if k not in proposal]
    if missing:
        fail(f"proposal missing fields: {', '.join(missing)}")
        return dict(result="FAIL", reasons=reasons, warnings=warnings, numbers=numbers, overrides=applied)
    tk = proposal["ticker"]
    other = eff.get("other_tickers") if tk not in eff["allowed_tickers"] else None
    if tk not in eff["allowed_tickers"] and not other:
        fail(f"{tk} is not an allowed ticker ({', '.join(eff['allowed_tickers'])})")
    try:
        qty = int(proposal["qty"])
        limit = float(proposal["limit"])
    except (TypeError, ValueError):
        fail("qty or limit is not a number")
        return dict(result="FAIL", reasons=reasons, warnings=warnings, numbers=numbers, overrides=applied)
    if qty < 1 or qty != proposal["qty"] or isinstance(proposal["qty"], bool):
        fail("qty must be a positive whole number")
    if not limit > 0 or not math.isfinite(limit):
        fail("limit must be a number above 0")
    elif abs(limit * 100 - round(limit * 100)) > 1e-6:
        fail(f"limit {limit} is not in whole cents")
    if proposal["direction"] not in ("debit", "credit"):
        fail("direction must be debit or credit")
    exp = parse_day(proposal["expiry"])
    legs = proposal["legs"] if isinstance(proposal["legs"], list) else []
    if not legs:
        fail("no legs")
    for l in legs:
        if l.get("right") not in ("C", "P") or l.get("side") not in ("long", "short") or not (as_num(l.get("strike")) or 0) > 0:
            fail(f"malformed leg {l}")
        n = l.get("ratio", 1)
        if type(n) is not int or n < 1 or (len(legs) == 1 and n != 1):
            fail(f"leg ratio {n!r}: whole numbers only, and for a single option the count goes in qty")
        if l.get("expiry", proposal["expiry"]) != proposal["expiry"]:
            fail("legs with different expiries (calendars, diagonals) are not supported: fail closed")
    if legs and all(l.get("side") == "long" for l in legs) and proposal["direction"] != "debit":
        fail("a bought option costs money: direction must be debit")
    if eff.get("single_legs_only") and (len(legs) != 1 or legs[0].get("side") != "long"):
        fail("only one bought call or put, no spreads (user, 2026-12-22, paper_trading/real_rules.md)")
    if exp is None:
        fail("expiry is not a date")
    elif exp < now.astimezone(ET).date():
        fail(f"expiry {exp} is in the past")
    if reasons:
        return dict(result="FAIL", reasons=reasons, warnings=warnings, numbers=numbers, overrides=applied)

    debit = limit if proposal["direction"] == "debit" else -limit
    max_loss, bounded, fees = structure_risk(legs, debit, qty, fee)
    numbers.update(max_loss=round(max_loss, 2), entry_fees=round(fees, 2))
    if not max_loss > fees + 1e-9:
        fail("max loss works out to nothing: check the direction and the limit")
    if eff.get("defined_risk_only", True):
        if not bounded:
            fail("loss is not bounded (uncovered short call): defined-risk structures only")
        for right in ("C", "P"):
            lo = sum(int(l.get("ratio", 1)) for l in legs if l["right"] == right and l["side"] == "long")
            sh = sum(int(l.get("ratio", 1)) for l in legs if l["right"] == right and l["side"] == "short")
            if sh > lo:
                fail(f"naked short {'call' if right == 'C' else 'put'}: {sh} short vs {lo} long; no naked options")
    cap = float(eff["per_trade_max_loss"])
    if max_loss > cap + 1e-9:
        fail(f"max loss ${max_loss:.2f} is above the ${cap:.0f} per-trade limit")

    # 2. sleeve rules
    sleeve = proposal["sleeve"]
    positions = snapshot.get("positions")
    orders = snapshot.get("working_orders")
    if not isinstance(positions, list) or not isinstance(orders, list):
        fail("snapshot needs positions and working_orders lists (empty lists are fine)")
        positions, orders = positions if isinstance(positions, list) else [], orders if isinstance(orders, list) else []
    opening = [o for o in orders if o.get("effect") != "close"]          # an unknown effect counts as opening
    if sleeve == "small":
        sc = eff["sleeves"]["small"]
        if max_loss > float(sc["max_loss"]) + 1e-9:
            fail(f"max loss ${max_loss:.2f} is above the ${float(sc['max_loss']):.0f} small-trade cap "
                 f"(paper_trading/real_rules.md); a different cap needs the user's decision recorded as an override")
        untagged = [p.get("id", "?") for p in positions + opening if "sleeve" not in p]
        if untagged:
            fail(f"cannot count open small trades: no sleeve tag on {', '.join(map(str, untagged))}")
        listed = sc.get("outside_count", [])
        n_small = sum(max(1, int(as_num(p.get("trades", 1)) or 1)) for p in positions + opening
                      if not (p.get("sleeve") == "legacy" and on_outside_list(p, listed)))
        numbers["open_small_trades"] = n_small
        if n_small >= int(sc["max_open"]):
            fail(f"{n_small} small trade(s) already open or working; the limit is {sc['max_open']}")
        tp = proposal.get("take_profit")
        if proposal["direction"] == "debit":
            want = round(limit * (1 + float(sc["take_profit_pct"]) / 100), 2)
            if as_num(tp) is None:
                fail(f"small trades need a take-profit price fixed before entry (+{sc['take_profit_pct']}% = {want:.2f})")
            elif abs(float(tp) - want) > 0.011:
                fail(f"take-profit {float(tp):.2f} is not +{sc['take_profit_pct']}% of the {limit:.2f} debit ({want:.2f})")
        if sc.get("requires_time_stop"):
            ts = parse_time(proposal.get("time_stop"))
            if ts is None:
                fail("small trades need a time-stop date and time (ISO with offset)")
            elif ts <= now:
                fail("time stop is already past")
            elif exp is not None and ts.astimezone(ET).date() > exp:
                fail("time stop is after expiry")
    elif sleeve == "prereg":
        sid = proposal.get("strategy_id")
        if not sid or not registry_pass(sid, root):
            fail(f"strategy {sid!r} has no PASS verdict in the registry (desk/PREREG.md gates 1-9)")
    else:
        fail(f"sleeve {sleeve!r} is not allowed for real money (small or prereg only)")

    # 3. total open risk, counted without netting (stocks and index funds tend to fall together)
    open_risk, unknown = 0.0, []
    for p in positions + opening:
        r = position_risk(p, fee)
        if r is None:
            unknown.append(str(p.get("id", "?")))
        else:
            open_risk += r
    if unknown:
        fail(f"cannot compute max loss of open item(s) {', '.join(unknown)}")
    total_cap = float(eff["total_open_risk"])
    numbers.update(open_risk_before=round(open_risk, 2), open_risk_after=round(open_risk + max_loss, 2),
                   room_before=round(total_cap - open_risk, 2))
    if open_risk + max_loss > total_cap + 1e-9:
        fail(f"total open risk would be ${open_risk + max_loss:.2f}, above the ${total_cap:.0f} limit")

    # 3b. correlated scenario (information only; the binding check above is stricter)
    spots = snapshot.get("spots") or {}
    items = [(p, p.get("net_debit", None)) for p in positions] + [(proposal, debit)]
    if all(isinstance(spots.get(p.get("ticker")), (int, float)) for p, _ in items):
        worst = None
        for m in range(-20, 21):
            tot = 0.0
            for p, nd in items:
                if nd is None or "legs" not in p:
                    continue
                S = spots[p["ticker"]] * (1 + m / 100)
                q = int(p.get("qty", 1))
                tot += q * 100 * (payoff(p["legs"], S) - float(nd))
            worst = tot if worst is None else min(worst, tot)
        numbers["scenario_worst_same_move"] = round(worst, 2)
    else:
        warnings.append("spots missing: correlated same-move scenario not computed (sum of max losses still applied)")

    # 4. loss streak and weekly kill switch
    closed = snapshot.get("closed_trades")
    if not isinstance(closed, list):
        fail("closed_trades missing: cannot check the loss streak or the weekly kill switch")
    else:
        ks = eff["kill_switch"]
        rows = []
        for c in closed:
            t = parse_time(c.get("closed_at")) or (
                datetime.combine(parse_day(c.get("closed_at")), datetime.min.time(), ET).astimezone(timezone.utc)
                if parse_day(c.get("closed_at")) else None)
            if t is None or as_num(c.get("pnl")) is None:
                fail(f"closed trade without a usable time or pnl: {c}")
                continue
            rows.append((t, float(c["pnl"])))
        rows.sort()
        n = int(ks["loss_streak"])
        streak = 0
        for _, pnl in reversed(rows):
            if pnl < 0:
                streak += 1
            else:
                break
        numbers["loss_streak"] = streak
        local = now.astimezone(ET)
        monday = datetime.combine(local.date() - timedelta(days=local.weekday()), datetime.min.time(), ET)
        if streak >= n:
            if rows[-1][0] >= monday.astimezone(timezone.utc):
                fail(f"{streak} losses in a row: new real proposals are paused for the rest of the week")
            else:
                warnings.append(f"{streak} losses in a row, the last one before this week: the pause is over")
        week = sum(p for t, p in rows if t >= monday.astimezone(timezone.utc))
        numbers["week_realized"] = round(week, 2)
        if week <= -float(ks["weekly_realized_loss"]):
            fail(f"realized ${week:.2f} this week: kill switch (${ks['weekly_realized_loss']:.0f}) is on")

    # 5. reconciliation and snapshot freshness
    rec = snapshot.get("reconciliation") or {}
    rt = parse_time(rec.get("as_of"))
    if rec.get("status") != "clean":
        fail(f"broker and ledger are not reconciled (status {rec.get('status')!r}): run tools/reconcile.py")
    elif rt is None or too_old(rt, now, fresh.get("reconciliation", 3600)):
        fail("reconciliation is missing a time, too old, or dated in the future")
    st = parse_time(snapshot.get("as_of"))
    if st is None:
        fail("snapshot has no as_of time")
    elif stage != "draft" and too_old(st, now, fresh["snapshot"][stage]):
        fail(f"snapshot is {int((now - st).total_seconds())}s old, limit {fresh['snapshot'][stage]}s for {stage}")
    elif stage == "draft":
        warnings.append(f"snapshot age {int((now - st).total_seconds())}s (draft: not checked)")

    # 5b. the ids point at the contracts named, and a ticker off the standing list is big and liquid
    for msg in contract_mismatches(tk, proposal["expiry"], legs, snapshot):
        fail(msg)
    unknown = [f"{l['right']}{l['strike']}" for l in legs if not (snapshot.get("contracts") or {}).get(l.get("instrument_id", ""))]
    if unknown:
        (warnings.append if stage == "draft" else fail)(f"contract facts missing for {', '.join(unknown)}: pull get_option_instruments")
    if other:
        for msg in other_ticker_problems(tk, proposal["expiry"], legs, snapshot, other, now) + [earnings_problem(proposal, now)]:
            if msg:
                fail(msg)

    # 6. quotes for every leg, priced conservatively
    quotes = snapshot.get("quotes") or {}
    nat, mid, newest, priced = 0.0, 0.0, None, 0
    for l in legs:
        q = quotes.get(l.get("instrument_id", ""))
        if not q:
            fail(f"no quote for leg {l.get('right')}{l.get('strike')} ({l.get('instrument_id')})")
            continue
        try:
            bid, ask = float(q["bid"]), float(q["ask"])
        except (KeyError, TypeError, ValueError):
            fail(f"quote without bid/ask for {l.get('instrument_id')}")
            continue
        qt = parse_time(q.get("updated_at"))
        if qt is None:
            fail(f"quote without a time for {l.get('instrument_id')}")
            continue
        if not (0 <= bid <= ask) or ask <= 0:
            fail(f"bad quote {bid}/{ask} for {l.get('instrument_id')}")
            continue
        age = (now - qt).total_seconds()
        newest = qt if newest is None else max(newest, qt)
        if stage == "draft":
            pass
        elif too_old(qt, now, fresh["quote"][stage]):
            fail(f"quote for {l['right']}{l['strike']} is {int(age)}s old, limit {fresh['quote'][stage]}s for {stage}")
        m = (bid + ask) / 2
        if m > 0 and (ask - bid) / m * 100 > float(eff.get("wide_quote_warning_pct", 10)):
            warnings.append(f"wide quote on {l['right']}{l['strike']}: {bid:.2f}/{ask:.2f}")
        r = int(l.get("ratio", 1))
        nat += r * (ask if l["side"] == "long" else -bid)
        mid += r * leg_sign(l) * m
        priced += 1
    if priced == len(legs):
        numbers.update(mid=round(mid, 4), natural=round(nat, 4))
        if proposal["direction"] == "debit" and mid:
            numbers["limit_minus_mid"] = round(limit - mid, 4)
            if limit > nat + 1e-9:
                warnings.append(f"debit limit {limit:.2f} is above the natural price {nat:.2f}")
            elif limit < nat - 1e-9:
                warnings.append(f"limit {limit:.2f} is below the natural price {nat:.2f}: it may not fill; "
                                f"paying the natural price would make max loss "
                                f"${structure_risk(legs, nat, qty, fee)[0]:.2f}")
    if stage == "draft" and newest is not None:
        warnings.append(f"newest quote is {int((now - newest).total_seconds())}s old (draft: recheck before proposing)")

    # 7. market open for anything the user might act on
    if stage in ("propose", "place"):
        ms, detail = market_status(now)
        numbers["market"] = detail
        if ms != "open":
            fail(f"market not open ({detail})")

    # 8. approval at action time
    if stage == "place":
        a = proposal.get("approval") or {}
        at = parse_time(a.get("at"))
        words = a.get("approved_text")
        if not isinstance(words, str) or not re.search(r"\w", words):
            fail("place stage needs the user's own words of approval (approval.approved_text)")
        elif NO_WORDS.search(words):
            fail(f"the approval words read like a no: {words!r}")
        if at is None or (now - at).total_seconds() > float(fresh.get("approval", 1800)) or at > now + timedelta(seconds=5):
            fail("approval time missing, in the future, or older than the approval window")
        if a.get("order_text") != describe_order(proposal):
            fail(f"approved order text does not match the order: expected \"{describe_order(proposal)}\"")

    # 9. open positions near expiry with short legs (warning)
    for p in positions:
        pe = parse_day(p.get("expiry"))
        if pe and (pe - now.astimezone(ET).date()).days <= 1 and any(l.get("side") == "short" for l in p.get("legs", [])):
            warnings.append(f"{p.get('id')} has a short leg expiring {pe}: check assignment risk first")

    result = "FAIL" if reasons else ("DRAFT" if stage == "draft" else "PASS")
    return dict(result=result, reasons=reasons, warnings=warnings, numbers=numbers, overrides=applied,
                order=describe_order(proposal))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--rules", default=RULES_PATH)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--proposal", required=True)
    ap.add_argument("--now", help="ISO time with offset (tests and replays only)")
    a = ap.parse_args(argv)
    try:
        rules = load_rules(a.rules)
        with open(a.snapshot) as f:
            snap = json.load(f)
        with open(a.proposal) as f:
            prop = json.load(f)
    except (OSError, ValueError) as e:
        print(json.dumps(dict(result="FAIL", reasons=[f"cannot read inputs: {e}"]), indent=2))
        return 1
    now = parse_time(a.now) if a.now else None
    if a.now and now is None:
        print(json.dumps(dict(result="FAIL", reasons=["--now is not an ISO time with offset"]), indent=2))
        return 1
    out = check_proposal(prop, snap, rules, now=now)
    print(json.dumps(out, indent=2))
    return {"PASS": 0, "FAIL": 1, "DRAFT": 3}[out["result"]]


if __name__ == "__main__":
    sys.exit(main())
