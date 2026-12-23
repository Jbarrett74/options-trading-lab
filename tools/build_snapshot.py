"""Build a tools/risk_gate.py snapshot from the newest archived read-only pulls. Fetches nothing.

    python3 tools/archive_pulls.py                     # first, so this session's fresh pulls are archived
    python3 tools/build_snapshot.py --proposal prop.json --out snap.json
    python3 tools/risk_gate.py --snapshot snap.json --proposal prop.json

- positions, working orders, closed trades and the reconciliation: tools/reconcile.py on the archive
- quotes: the newest archived quote (data/archive/option_quotes.csv.gz) for each leg's instrument_id
- spots: the newest archived equity quote for each ticker in the positions and the proposal
- fundamentals: size and average daily shares of the proposal's ticker (get_equity_fundamentals)
- contracts: which option each leg's instrument_id really is (get_option_instruments)
Old archives give old times, and the gate then fails. That is intended.
Exit codes: 0 written, 2 inputs missing.
"""
import argparse, csv, glob, gzip, json, os, sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reconcile as R  # noqa: E402

ARCH_ROOT = os.path.join(R.ROOT, "data", "archive")


def latest_quotes(ids, path):
    best, oi = {}, {}
    with gzip.open(path, "rt", newline="") as f:
        for r in csv.DictReader(f):
            i = r.get("instrument_id")
            if i not in ids:
                continue
            if r.get("bid_price") and r.get("ask_price") and (i not in best or r["updated_at"] > best[i]["updated_at"]):
                best[i] = r
            if r.get("open_interest") and (i not in oi or r["updated_at"] > oi[i][1]):   # not every pull carries it
                oi[i] = (float(r["open_interest"]), r["updated_at"])
    return {i: dict(bid=float(r["bid_price"]), ask=float(r["ask_price"]), updated_at=r["updated_at"],
                    **(dict(open_interest=oi[i][0], open_interest_at=oi[i][1]) if i in oi else {})) for i, r in best.items()}


def contract_facts(ids, path):
    if not ids or not os.path.exists(path):
        return {}
    with gzip.open(path, "rt", newline="") as f:
        return {r["id"]: dict(symbol=r["symbol"], expiry=r["expiration_date"], right=(r["type"] or "?")[0].upper(),
                              strike=float(r["strike"])) for r in csv.DictReader(f) if r.get("id") in ids and r.get("strike")}


def latest_fundamentals(symbol, arch, days=7):
    """Newest archived size and average daily shares for one ticker. {} when there is none in the last files."""
    for path in sorted(glob.glob(os.path.join(arch, "*.jsonl.gz")), reverse=True)[:days]:
        best = None
        with gzip.open(path, "rt") as f:
            for line in f:
                r = json.loads(line)
                if r.get("tool") != "get_equity_fundamentals" or (best and r["ts_utc"] <= best["as_of"]):
                    continue
                try:
                    rows = json.loads(r["output"])["data"]["results"]
                except (ValueError, KeyError, TypeError):
                    continue
                for x in rows:
                    if x and x.get("symbol") == symbol:
                        num = lambda v: float(v) if v not in (None, "") else None  # noqa: E731
                        best = dict(as_of=r["ts_utc"], market_date=x.get("market_date"), market_cap=num(x.get("market_cap")),
                                    average_volume=num(x.get("average_volume_30_days") or x.get("average_volume")))
        if best:
            return best
    return {}


def latest_spots(symbols, path):
    best = {}
    with gzip.open(path, "rt", newline="") as f:
        for r in csv.DictReader(f):
            s, t = r.get("symbol"), r.get("venue_last_trade_time") or ""
            if s in symbols and r.get("last_trade_price") and (s not in best or t > best[s][1]):
                best[s] = (float(r["last_trade_price"]), t)
    return {s: v[0] for s, v in best.items()}, {s: v[1] for s, v in best.items()}


def build(proposal, arch_root=ARCH_ROOT, ledger=R.LEDGER, rules_path=R.RULES, today=None):
    orders, positions, equity, history, as_of = R.load_archive_inputs(os.path.join(arch_root, "robinhood"))
    rules = json.load(open(rules_path)) if os.path.exists(rules_path) else None
    rec = R.reconcile(orders, positions, R.read_ledger(ledger), equity, history, today, rules)
    frag = rec["snapshot_fragment"]
    ids = {l.get("instrument_id") for l in proposal.get("legs", []) if l.get("instrument_id")}
    quotes = latest_quotes(ids, os.path.join(arch_root, "option_quotes.csv.gz")) if ids else {}
    tickers = {p["ticker"] for p in frag["positions"]} | {proposal.get("ticker")}
    spots, spot_times = latest_spots(tickers, os.path.join(arch_root, "equity_quotes.csv.gz"))
    tk = proposal.get("ticker")
    funda = latest_fundamentals(tk, os.path.join(arch_root, "robinhood")) if tk else {}
    contracts = contract_facts(ids, os.path.join(arch_root, "option_instruments.csv.gz"))
    as_of_z = R.utc(as_of).isoformat().replace("+00:00", "Z") if R.utc(as_of) else None
    return dict(as_of=as_of_z, positions=frag["positions"], working_orders=frag["working_orders"],
                closed_trades=rec["closed_trades"], reconciliation=dict(status=rec["status"], as_of=as_of_z),
                reconciliation_findings=[f for f in rec["findings"] if f["severity"] != "info"],
                quotes=quotes, spots=spots, spot_times=spot_times,
                fundamentals={tk: funda} if funda else {}, contracts=contracts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--proposal", required=True)
    ap.add_argument("--out")
    ap.add_argument("--today")
    a = ap.parse_args(argv)
    try:
        prop = json.load(open(a.proposal))
        snap = build(prop, today=date.fromisoformat(a.today) if a.today else None)
    except (OSError, ValueError) as e:
        print(f"inputs missing: {e}", file=sys.stderr)
        return 2
    text = json.dumps(snap, indent=1)
    if a.out:
        with open(a.out, "w") as f:
            f.write(text + "\n")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
