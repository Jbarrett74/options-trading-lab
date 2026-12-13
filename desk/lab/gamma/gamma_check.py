#!/usr/bin/env python3
"""Live gamma (GEX) check for the daily run. Forward-test gate only: there is no historical
open interest, so nothing here can be backtested (desk/PREREG.md, desk/specs/INDEX.md "Gamma").

Input : a chain snapshot CSV with columns expiry,type,strike,gamma,open_interest,bid,ask,iv
        (extra columns are ignored; updated_at_utc, if present, sets the default as-of time)
        and the underlying spot.
Output: one JSON line on stdout.

What it computes (ideas reused from paper_trading/gex.py, gex_calc.py, gex_flip_scan.py):
  * Exposure per contract = gamma x OI x 100 x spot^2 x 0.01  (dollars of delta per 1% move).
  * net_gex           : calls positive, puts negative (dealers long calls / short puts; the
                        convention both GitHub repos and this lab use).
  * net_gex_short_all : alternative dealer sign, dealers short every contract customers hold
                        (the one dealer finding that survived in YichengYang's work). It is
                        minus the gross exposure, so it is never positive: a size reading, not
                        a regime reading.
  * Flip, three definitions (INDEX.md):
      cumsum     jay-nilesh-patel: strike where the cumulative net exposure, summed from the
                 lowest strike up, changes sign (linear interpolation).
      per_strike YichengYang: where per-strike net exposure changes sign between adjacent
                 strikes (linear interpolation), crossing nearest spot, preferring within 2%.
      scenario   this lab: spot level where total exposure, recomputed with Black-Scholes gamma
                 at that spot (OI and IV held fixed), crosses zero. Grid +/-5%.
  * Call wall: strike >= spot with the largest positive net exposure.
    Put wall : strike <= spot with the most negative net exposure.
  * Regime (primary): "near_flip" if the scenario flip is within 0.5% of spot, else the sign of
    net_gex ("positive"/"negative"). regime_by_flip gives the label under each definition
    (scenario: sign of the model total at spot; cumsum/per_strike: spot above flip = positive).
  * gate_vote: the lab's existing mapping (STATUS.md 12/10): negative -> bearish,
    positive -> bullish, near_flip -> abstain. A hypothesis under forward test, not an edge.

Missing gamma (Robinhood leaves it blank on some deep in-the-money contracts) is filled with
Black-Scholes gamma using the IV of the nearest strike with an IV in the same expiry and type
(then any type). Rows still without gamma are dropped and counted.

Usage:
  python3 desk/lab/gamma/gamma_check.py --chain desk/lab/gamma/snapshots/SPY_2026-12-11_close.csv \
      --spot 705.37 --ticker SPY [--asof 2026-12-11T21:15:00Z] [--rate 0.04] \
      [--log desk/lab/gamma/log.csv --event map_am|pin_1430 --notes "..."]
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import sys

R_DEFAULT = 0.04            # same as desk/lab/engine.py
NEAR_FLIP = 0.005           # 0.5% of spot
SCEN_RANGE = 0.05           # scenario grid +/-5%
SCEN_STEP = 0.0005          # grid step, fraction of spot
PER_STRIKE_PREF = 0.02      # YichengYang: prefer a crossing within 2% of spot
MIN_T_YEARS = 1.0 / (365 * 24)   # one hour floor
# Early-close days (13:00 ET). Expiries on these days stop trading at 13:00.
HALF_DAYS = {"2026-11-27", "2026-12-24", "2027-11-26", "2027-12-24"}


# ---------------------------------------------------------------- helpers
def _ny_offset_hours(d):
    """US Eastern UTC offset for a date: -4 in DST (2nd Sun Mar to 1st Sun Nov), else -5."""
    y = d.year
    mar = dt.date(y, 3, 8)
    dst_start = mar + dt.timedelta(days=(6 - mar.weekday()) % 7)
    nov = dt.date(y, 11, 1)
    dst_end = nov + dt.timedelta(days=(6 - nov.weekday()) % 7)
    return -4 if dst_start <= d < dst_end else -5


def expiry_utc(expiry):
    d = dt.date.fromisoformat(expiry)
    hour = 13 if expiry in HALF_DAYS else 16
    return dt.datetime(d.year, d.month, d.day, hour, tzinfo=dt.timezone.utc) - \
        dt.timedelta(hours=_ny_offset_hours(d))


def parse_time(s):
    s = s.strip().replace("Z", "+00:00")
    t = dt.datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def years_to_expiry(expiry, asof):
    return max((expiry_utc(expiry) - asof).total_seconds() / (365.0 * 86400), MIN_T_YEARS)


def bs_gamma(S, K, iv, T, r=R_DEFAULT):
    if iv is None or iv <= 0 or T <= 0 or S <= 0:
        return 0.0
    v = iv * math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * iv * iv) * T) / v
    return math.exp(-0.5 * d1 * d1) / math.sqrt(2 * math.pi) / (S * v)


def _f(x):
    x = (x or "").strip()
    return float(x) if x else None


def load_chain(path):
    rows = []
    with open(path, newline="") as fh:
        for r in csv.DictReader(fh):
            rows.append(dict(expiry=r["expiry"].strip(), type=r["type"].strip().lower(),
                             strike=float(r["strike"]), gamma=_f(r.get("gamma")),
                             oi=int(float(r.get("open_interest") or 0)), iv=_f(r.get("iv")),
                             bid=_f(r.get("bid")), ask=_f(r.get("ask")),
                             updated=(r.get("updated_at_utc") or "").strip()))
    return rows


def fill_missing(rows, S, asof, r):
    """Fill missing gamma (and IV) from the nearest strike's IV. Returns (rows_used, filled, dropped)."""
    filled = dropped = 0
    out = []
    for x in rows:
        if x["gamma"] is not None and x["iv"] is not None:
            out.append(x)
            continue
        iv = x["iv"]
        if iv is None:
            for same_type in (True, False):
                cands = [y for y in rows if y["expiry"] == x["expiry"] and y["iv"]
                         and (y["type"] == x["type"]) == same_type]
                if cands:
                    iv = min(cands, key=lambda y: abs(y["strike"] - x["strike"]))["iv"]
                    break
        if iv is None:
            if x["gamma"] is None:
                dropped += 1
                continue
        y = dict(x)
        y["iv"] = iv
        if x["gamma"] is None:
            y["gamma"] = bs_gamma(S, x["strike"], iv, years_to_expiry(x["expiry"], asof), r)
            filled += 1
        out.append(y)
    return out, filled, dropped


def exposure(gamma, oi, S):
    return gamma * oi * 100.0 * S * S * 0.01


def sign_of(x):
    return 1 if x > 0 else (-1 if x < 0 else 0)


def crossings(xs, ys):
    """Linear-interpolated zero crossings of ys over sorted xs."""
    out = []
    for i in range(1, len(xs)):
        a, b = ys[i - 1], ys[i]
        if a == 0:
            out.append(xs[i - 1])
        elif (a < 0) != (b < 0) and b != 0:
            out.append(xs[i - 1] + (xs[i] - xs[i - 1]) * (-a) / (b - a))
    if ys and ys[-1] == 0:
        out.append(xs[-1])
    return sorted(set(out))


def nearest(levels, S, prefer_within=None):
    if not levels:
        return None
    if prefer_within is not None:
        close = [v for v in levels if abs(v - S) / S <= prefer_within]
        if close:
            levels = close
    return min(levels, key=lambda v: abs(v - S))


def model_total(rows, s, asof, r):
    t = 0.0
    for x in rows:
        g = bs_gamma(s, x["strike"], x["iv"], years_to_expiry(x["expiry"], asof), r)
        t += (1 if x["type"] == "call" else -1) * exposure(g, x["oi"], s)
    return t


def label_vs_flip(S, flip):
    if flip is None:
        return None
    if abs(S - flip) / S <= NEAR_FLIP:
        return "near_flip"
    return "positive" if S > flip else "negative"


# ---------------------------------------------------------------- main computation
def compute(rows, S, asof, ticker="", r=R_DEFAULT):
    used, filled, dropped = fill_missing(rows, S, asof, r)
    if not used:
        raise ValueError("no usable rows in chain")

    call_gex = put_gex = 0.0
    per_strike = {}
    per_strike_call = {}
    per_strike_put = {}
    by_expiry = {}
    for x in used:
        e = exposure(x["gamma"], x["oi"], S)
        signed = e if x["type"] == "call" else -e
        if x["type"] == "call":
            call_gex += e
            per_strike_call[x["strike"]] = per_strike_call.get(x["strike"], 0.0) + e
        else:
            put_gex += e
            per_strike_put[x["strike"]] = per_strike_put.get(x["strike"], 0.0) + e
        per_strike[x["strike"]] = per_strike.get(x["strike"], 0.0) + signed
        by_expiry[x["expiry"]] = by_expiry.get(x["expiry"], 0.0) + signed
    net = call_gex - put_gex
    short_all = -(call_gex + put_gex)

    ks = sorted(per_strike)
    vals = [per_strike[k] for k in ks]

    # flip 1: cumulative sum from the lowest strike up
    cum, c = [], 0.0
    for v in vals:
        c += v
        cum.append(c)
    cum_x = crossings(ks, cum)
    flip_cumsum = nearest(cum_x, S)

    # flip 2: per-strike sign change, nearest spot, prefer within 2%
    ps_x = crossings(ks, vals)
    flip_per_strike = nearest(ps_x, S, PER_STRIKE_PREF)

    # flip 3: scenario recompute of total exposure across spot levels
    n = int(round(SCEN_RANGE / SCEN_STEP))
    grid = [S * (1 + SCEN_STEP * i) for i in range(-n, n + 1)]
    tot = [model_total(used, s, asof, r) for s in grid]
    sc_x = crossings(grid, tot)
    flip_scenario = nearest(sc_x, S)
    model_at_spot = model_total(used, S, asof, r)

    # walls
    above = [k for k in ks if k >= S and per_strike[k] > 0]
    below = [k for k in ks if k <= S and per_strike[k] < 0]
    call_wall = max(above, key=lambda k: per_strike[k]) if above else None
    put_wall = min(below, key=lambda k: per_strike[k]) if below else None

    # regime
    if flip_scenario is not None and abs(S - flip_scenario) / S <= NEAR_FLIP:
        regime = "near_flip"
    else:
        regime = {1: "positive", -1: "negative", 0: "near_flip"}[sign_of(net)]
    if flip_scenario is not None and abs(S - flip_scenario) / S <= NEAR_FLIP:
        reg_scen = "near_flip"
    else:
        reg_scen = {1: "positive", -1: "negative", 0: "near_flip"}[sign_of(model_at_spot)]
    regime_by_flip = {
        "cumsum": label_vs_flip(S, flip_cumsum) or {1: "positive", -1: "negative", 0: "near_flip"}[sign_of(net)],
        "per_strike": label_vs_flip(S, flip_per_strike) or {1: "positive", -1: "negative", 0: "near_flip"}[sign_of(net)],
        "scenario": reg_scen,
    }
    vote = {"negative": "bearish", "positive": "bullish", "near_flip": "abstain"}[regime]

    times = [x["updated"] for x in rows if x["updated"]]
    rnd = lambda v: None if v is None else round(v, 2)
    return {
        "ticker": ticker,
        "asof_utc": asof.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "quotes_utc": [min(times), max(times)] if times else None,
        "spot": S,
        "n_contracts": len(used),
        "n_gamma_filled": filled,
        "n_dropped": dropped,
        "expiries": sorted(by_expiry),
        "strikes": [ks[0], ks[-1], len(ks)],
        "units": "USD of delta per 1% move",
        "net_gex": round(net),
        "net_gex_short_all": round(short_all),
        "call_gex": round(call_gex),
        "put_gex": round(-put_gex),
        "net_gex_by_expiry": {k: round(v) for k, v in sorted(by_expiry.items())},
        "model_net_gex_at_spot": round(model_at_spot),
        "regime": regime,
        "gate_vote": vote,
        "flip": {"cumsum": rnd(flip_cumsum), "per_strike": rnd(flip_per_strike),
                 "scenario": rnd(flip_scenario)},
        "flip_all": {"cumsum": [rnd(v) for v in cum_x], "per_strike_n": len(ps_x),
                     "scenario": [rnd(v) for v in sc_x]},
        "regime_by_flip": regime_by_flip,
        "flips_disagree": len(set(regime_by_flip.values())) > 1,
        "call_wall": call_wall,
        "call_wall_gex": None if call_wall is None else round(per_strike[call_wall]),
        "put_wall": put_wall,
        "put_wall_gex": None if put_wall is None else round(per_strike[put_wall]),
        "call_wall_calls_only": max((k for k in per_strike_call if k >= S), key=lambda k: per_strike_call[k], default=None),
        "put_wall_puts_only": max((k for k in per_strike_put if k <= S), key=lambda k: per_strike_put[k], default=None),
        "dist_to_flip_pct": None if flip_scenario is None else round((S - flip_scenario) / S * 100, 3),
    }


LOG_HEADER = ["date", "time_et", "ticker", "event", "spot", "ref_spot", "net_gex", "net_gex_short_all",
              "regime", "gate_vote", "flip_cumsum", "flip_per_strike", "flip_scenario",
              "regime_cumsum", "regime_per_strike", "regime_scenario", "call_wall", "put_wall",
              "expiries", "n_contracts", "move_abs_pct", "range_pct", "pin_wall", "err_wall",
              "err_flat", "wall_closer", "candidate_id", "strategy", "candidate_dir",
              "gamma_agrees", "pnl", "snapshot", "notes"]


def append_log(path, out, event, snapshot="", notes=""):
    """Append one map row (event map_am or pin_1430) to desk/lab/gamma/log.csv (see FORWARD_TEST.md)."""
    asof = parse_time(out["asof_utc"])
    et = asof + dt.timedelta(hours=_ny_offset_hours(asof.date()))
    rec = {k: "" for k in LOG_HEADER}
    rec.update(date=et.strftime("%Y-%m-%d"), time_et=et.strftime("%H:%M"), ticker=out["ticker"],
               event=event, spot=out["spot"], net_gex=out["net_gex"],
               net_gex_short_all=out["net_gex_short_all"], regime=out["regime"],
               gate_vote=out["gate_vote"], snapshot=snapshot, notes=notes,
               expiries=" ".join(out["expiries"]), n_contracts=out["n_contracts"])
    for d in ("cumsum", "per_strike", "scenario"):
        rec["flip_" + d] = "" if out["flip"][d] is None else out["flip"][d]
        rec["regime_" + d] = out["regime_by_flip"][d]
    rec["call_wall"] = "" if out["call_wall"] is None else out["call_wall"]
    rec["put_wall"] = "" if out["put_wall"] is None else out["put_wall"]
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=LOG_HEADER, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow(rec)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--chain", required=True, help="chain snapshot CSV")
    ap.add_argument("--spot", required=True, type=float)
    ap.add_argument("--ticker", default="")
    ap.add_argument("--asof", default=None,
                    help="ISO time (UTC if no offset). Default: latest updated_at_utc in the file, else now.")
    ap.add_argument("--rate", type=float, default=R_DEFAULT)
    ap.add_argument("--log", default=None, help="append a row to this log (desk/lab/gamma/log.csv)")
    ap.add_argument("--event", default="map_am", choices=["map_am", "pin_1430"])
    ap.add_argument("--notes", default="")
    a = ap.parse_args(argv)
    rows = load_chain(a.chain)
    if a.asof:
        asof = parse_time(a.asof)
    else:
        times = [x["updated"] for x in rows if x["updated"]]
        asof = parse_time(max(times)) if times else dt.datetime.now(dt.timezone.utc)
    out = compute(rows, a.spot, asof, a.ticker, a.rate)
    out["chain_file"] = a.chain
    if a.log:
        append_log(a.log, out, a.event, a.chain, a.notes)
    print(json.dumps(out, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
