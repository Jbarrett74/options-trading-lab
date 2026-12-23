"""Turns saved Robinhood calls into the files the exit-rule test reads. No typing of ids or prices by hand.
    python3 pull.py ids    reads every contract lookup in the session logs, writes contracts.csv and batches.txt (ready-made bar requests)
    python3 pull.py bars   reads every daily-bar pull in the session logs, writes bars.csv.gz and prints what is missing"""
import csv, gzip, json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE)))); sys.path.insert(0, os.path.join(ROOT, "tools")); sys.path.insert(0, HERE)
import archive_pulls as A


def calls(tool):
    uses, res = A.scan()
    for k, (ts, name, inp) in uses.items():
        if name.split("__")[-1] == tool and k in res:
            txt = res[k]
            try: j = json.loads(txt)
            except ValueError: continue
            if isinstance(j, list): j = json.loads(j[0]["text"])
            if isinstance(j, dict) and isinstance(j.get("data"), dict): yield inp, j["data"]


def wanted():
    L = pd.read_csv(f"{HERE}/lookups.csv"); new = [(r.ticker, e, r.type, float(r.strike), "new") for r in L.itertuples() for e in r.expirations.split(",")]
    F = pd.read_csv(f"{HERE}/onfile.csv"); old = [(r.ticker, r.expiry, r.type, float(r.strike), "onfile") for r in F.itertuples()]
    return pd.DataFrame(new + old, columns=["ticker", "expiry", "type", "strike", "src"])


def ids():
    a = pd.read_csv(f"{ROOT}/data/archive/option_instruments.csv.gz"); have = {(r.symbol, r.expiration_date, r.type, float(r.strike)): r.id for r in a.itertuples()}
    for _, d in calls("get_option_instruments"):
        for i in d.get("instruments") or []: have[(i["chain_symbol"], i["expiration_date"], i["type"], float(i["strike_price"]))] = i["id"]
    W = wanted(); W["id"] = [have.get((r.ticker, r.expiry, r.type, r.strike)) for r in W.itertuples()]; W = W.sort_values(["expiry", "ticker", "type"]); W.to_csv(f"{HERE}/contracts.csv", index=False)
    m = W[W.id.isna()]; print("contracts", len(W), "| with id", int(W.id.notna().sum()), "| missing", len(m))
    L = pd.read_csv(f"{HERE}/lookups.csv"); miss = {(r.ticker, r.type, r.strike) for r in m.itertuples()}
    with open(f"{HERE}/todo_lookups.txt", "w") as f:
        for r in L.itertuples():
            es = sorted(x.expiry for x in m.itertuples() if (x.ticker, x.type, x.strike) == (r.ticker, r.type, float(r.strike)))
            if es: f.write(f"chain_symbol={r.ticker} state=expired type={r.type} strike_price={float(r.strike):.4f} expiration_dates={','.join(es)}\n")
    g = W[W.id.notna()].reset_index(drop=True); n = 0
    with open(f"{HERE}/batches.txt", "w") as f:
        for i in range(0, len(g), 10):
            b = g.iloc[i:i + 10]; lo = pd.Timestamp(b.expiry.min()) - pd.Timedelta(days=45); hi = pd.Timestamp(b.expiry.max()) + pd.Timedelta(days=1); lo = min(lo, hi - pd.Timedelta(days=100)); n += 1
            f.write(json.dumps({"instrument_ids": list(b.id), "interval": "day", "start_time": str(lo.date()), "end_time": str(hi.date())}) + "\n")
    print("lookups left:", sum(1 for _ in open(f"{HERE}/todo_lookups.txt")), "(todo_lookups.txt) | bar requests:", n, "(batches.txt)")


def bars():
    C = pd.read_csv(f"{HERE}/contracts.csv"); C = C[C.id.notna()]; want = set(C.id); rows = {}
    for inp, d in calls("get_option_historicals"):
        if inp.get("interval") != "day": continue
        for r in d.get("results") or []:
            if r.get("instrument_id") not in want: continue
            for b in r.get("bars") or []: rows[(r["instrument_id"], b["begins_at"][:10])] = (b.get("open_price"), b.get("high_price"), b.get("low_price"), b.get("close_price"), int(bool(b.get("interpolated"))))
    with gzip.open(f"{HERE}/bars.csv.gz", "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "date", "open", "high", "low", "close", "interpolated"]); [w.writerow((*k, *v)) for k, v in sorted(rows.items())]
    got = {k[0] for k in rows}; print("contracts with an id", len(C), "| with bars", len(got), "| bars", len(rows), "| interpolated", sum(v[4] for v in rows.values()))
    miss = C[~C.id.isin(got)]; print("no bars for:", miss[["ticker", "expiry", "type", "strike"]].to_string(index=False) if len(miss) else "none")


if __name__ == "__main__": {"ids": ids, "bars": bars}[sys.argv[1]]()
