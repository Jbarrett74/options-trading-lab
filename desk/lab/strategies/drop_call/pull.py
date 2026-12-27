"""Bookkeeping for the option prices of the drop-day call test. Reads tool answers straight from the session logs, so no id is typed by hand.
    python3 pull.py next     prints the next calls to make: contract lookups first, then price calls (10 contracts each)
    python3 pull.py status   counts only
Writes contracts.csv and bars.csv.gz on every run. No profit is computed here."""
import collections, csv, datetime as dt, glob, gzip, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
LOG = "/root/.claude/projects/-home-user-options-trading-lab/"; SINCE = dt.datetime(2026, 12, 27, 19, 30, tzinfo=dt.timezone.utc).timestamp()
key = lambda t, e, k: (t, e, f"{float(k):.2f}")
ids, tried, bars, seen = {}, set(), collections.defaultdict(dict), set()


def eat(txt):
    try: d = json.loads(txt)
    except ValueError: return
    for x in d.get("data", {}).get("results", []) or []:
        seen.add(x["instrument_id"])
        for b in x.get("bars") or []: bars[x["instrument_id"]][b["begins_at"][:10]] = (b.get("open_price"), b.get("high_price"), b.get("low_price"), b.get("close_price"), int(bool(b.get("interpolated"))))


def logs():
    use = {}
    for f in glob.glob(LOG + "**/*.jsonl", recursive=True):
        if os.path.getmtime(f) < SINCE: continue
        for l in open(f, errors="replace"):
            if "get_option_" not in l and "tool_result" not in l: continue
            try: c = json.loads(l).get("message", {}).get("content")
            except (ValueError, AttributeError): continue
            for x in c if isinstance(c, list) else []:
                if not isinstance(x, dict): continue
                if x.get("type") == "tool_use" and x.get("name", "").endswith(("get_option_instruments", "get_option_historicals")): use[x["id"]] = (x["name"].split("__")[-1], x["input"])
                elif x.get("type") == "tool_result" and x.get("tool_use_id") in use:
                    n, inp = use[x["tool_use_id"]]; t = x.get("content"); t = t if isinstance(t, str) else "".join(y.get("text", "") for y in (t or []) if isinstance(y, dict))
                    if n == "get_option_historicals":
                        g = re.search(r"saved to (/\S+?\.(?:txt|json))", t); eat(open(g.group(1)).read() if g and os.path.exists(g.group(1)) else t); continue
                    try: o = json.loads(t)
                    except ValueError: continue
                    for q in o.get("data", {}).get("instruments", []) or []:
                        if q["type"] == "call": ids[key(q["chain_symbol"], q["expiration_date"], q["strike_price"])] = q["id"]
                    if inp.get("strike_price") and inp.get("chain_symbol"): tried.update(key(inp["chain_symbol"], e.strip(), inp["strike_price"]) for e in (inp.get("expiration_dates") or "").split(",") if e.strip())


def main(mode):
    logs(); D = list(csv.DictReader(open(f"{HERE}/days.csv"))); want = collections.defaultdict(set); dead = []
    for r in D:
        ks = [r["strike"]] + [k for k in r["strikes"].split() if k != r["strike"]]
        if not r["id"]:
            hit = next((k for k in ks if key(r["ticker"], r["expiry"], k) in ids), None)
            if hit: r["strike"], r["id"] = hit, ids[key(r["ticker"], r["expiry"], hit)]
            else:
                left = [k for k in ks if key(r["ticker"], r["expiry"], k) not in tried]
                if left: want[(r["ticker"], left[0])].add(r["expiry"])
                else: dead.append((r["ticker"], r["expiry"], r["strikes"]))
    with open(f"{HERE}/contracts.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["ticker", "drop_day", "expiry", "strike", "id"]); [w.writerow([r["ticker"], r["drop_day"], r["expiry"], r["strike"], r["id"]]) for r in D if r["id"]]
    ok = {r["id"] for r in D if r["id"]}
    old = f"{ROOT}/desk/lab/strategies/exit_rule/bars.csv.gz"                      # the sell-rule test already holds some of these contracts
    for b in csv.DictReader(gzip.open(old, "rt")):
        if b["id"] in ok: seen.add(b["id"]); bars[b["id"]].setdefault(b["date"], (b["open"], b["high"], b["low"], b["close"], int(b["interpolated"])))
    with gzip.open(f"{HERE}/bars.csv.gz", "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "date", "open", "high", "low", "close", "interpolated"]); [w.writerow((i, d, *v)) for i in sorted(ok) for d, v in sorted(bars.get(i, {}).items())]
    todo = sorted({(r["expiry"], r["id"]) for r in D if r["id"] and r["id"] not in seen})
    print(f"drop days {len(D)}, with a contract {sum(bool(r['id']) for r in D)}, lookups left {len(want)}, contracts without prices {len(todo)}, no strike found {len(dead)}")
    if mode != "next": return
    if want:
        print("CONTRACT LOOKUPS, get_option_instruments with type=call state=expired and:")
        for (t, k), es in sorted(want.items()): print(f"chain_symbol={t} strike_price={float(k):.4f} expiration_dates={','.join(sorted(es))}")
    elif todo:
        print("PRICE CALLS, get_option_historicals with interval=day and:")
        for j in range(0, len(todo), 10):
            g = todo[j:j + 10]; a = dt.date.fromisoformat(g[0][0]) - dt.timedelta(days=270); b = dt.date.fromisoformat(g[-1][0]) + dt.timedelta(days=1); print(f"start_time={a} end_time={b} instrument_ids={json.dumps([i for _, i in g])}")
    else: print("DONE. Nothing left to pull.", "No strike found for:" if dead else "", dead or "")


if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else "status")
