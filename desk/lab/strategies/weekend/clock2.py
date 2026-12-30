"""desk/specs/odds_clock2_2026-12-30.md: w fixed at 0.2, on 40 pairs of 2023 and 2024.
    python3 clock2.py build IDS.csv    pairs2.csv.gz and contracts2.csv from the saved pulls of 2026-12-30
    python3 clock2.py                  the test"""
import csv, gzip, json, os, sys
import pandas as pd
import weekend as W, clock as K
HERE = W.HERE; ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 4))


def build(ids):
    c = pd.read_csv(ids); c["event"] = c.symbol + "-" + c.expiry; known, got = {}, {}
    for line in gzip.open(f"{ROOT}/data/archive/robinhood/2026-12-30.jsonl.gz", "rt"):
        if "get_option_instruments" not in line[:400] and "get_option_historicals" not in line[:400]: continue
        t = json.loads(line)["output"]
        if '{"data"' not in t: continue
        d = json.JSONDecoder().raw_decode(t[t.index('{"data"'):])[0]["data"]
        for x in d.get("instruments", []): known[x["id"]] = (x["chain_symbol"], x["expiration_date"], float(x["strike_price"]), x["type"])
        for x in d.get("results", []):
            for b in x.get("bars", []):
                if "instrument_id" in x and x.get("interval") == "day" and not b.get("interpolated"): got[(x["instrument_id"], b["begins_at"][:10])] = float(b["close_price"])
    rows = []
    for r in c.itertuples():
        for i, kind in ((r.call_id, "call"), (r.put_id, "put")):
            assert known[i] == (r.symbol, r.expiry, float(r.strike), kind), (i, known[i], r)
            rows += [(r.event, kind, d, v) for (j, d), v in got.items() if j == i]
    pd.DataFrame(rows, columns=["event", "type", "date", "close"]).sort_values(["event", "type", "date"]).to_csv(f"{HERE}/pairs2.csv.gz", index=False)
    c.to_csv(f"{HERE}/contracts2.csv", index=False); print(len(c), "pairs", len(rows), "closes", c.event.nunique() - len({r[0] for r in rows}), "without prices")


def main():
    c = pd.read_csv(f"{HERE}/contracts2.csv")
    p = pd.read_csv(f"{HERE}/pairs2.csv.gz").pivot(index=["event", "date"], columns="type", values="close").dropna().reset_index().merge(c[["event", "expiry", "strike"]], on="event")
    b = W.steps(p, "event", list(W.FUNDS["SPY"].index)); b = b[b[["call", "put", "call0", "put0"]].min(axis=1) >= .05].copy()
    k = b.strike.astype(float); v = W.fit(b.call0.to_numpy(), (k + b.call0 - b.put0).to_numpy(), k.to_numpy(), b["T0"].to_numpy() / 365, pd.Series(1, b.index).to_numpy()); print("steps without a volatility", pd.isna(v).sum()); b = b[~pd.isna(v)]
    print(f"{b.event.nunique()} pairs, {len(b)} steps, {b.date.nunique()} dates, {b.groupby('kind').size().to_dict()}, {b.date.min()} to {b.date.max()}")
    def line(n, x):
        old, new = K.gap(x, None, True), K.gap(x, .2, True)
        print(f"{n:32s} calendar gap {old[0]:+6.2f} t {old[1]:+5.2f} | w 0.2 gap {new[0]:+6.2f} t {new[1]:+5.2f} | shrinks {100 * (1 - abs(new[0]) / abs(old[0])):.0f}% | weekend dates {new[4]}, weeknight {new[5]}"); return old, new
    old, new = line("all", b)
    print("1", "pass" if old[0] > 0 and old[1] >= 2 else "FAIL", "| 2", "pass" if abs(new[0]) <= .25 * abs(old[0]) else "FAIL")
    k = b.strike.astype(float); T = b["T0"] / 365; m = b.assign(v=W.fit(b.call0.to_numpy(), (k + b.call0 - b.put0).to_numpy(), k.to_numpy(), T.to_numpy(), pd.Series(1, b.index).to_numpy()))
    f0, f1, w0 = k + b.call0 - b.put0, k + b.call - b.put, b.call0 + b.put0; delta = 2 * W.bs(f0, k, T, m.v, 1)[1] - 1; h = (100 * (b.call + b.put - w0 - delta * (f1 - f0)) / w0).groupby(b.date).mean().sort_values()
    line("info: without 10 extreme dates", b[~b.date.isin([*h.index[:5], *h.index[-5:]])])
    for y in ("2023", "2024"): line("info: " + y, b[b.date.str[:4] == y])


if __name__ == "__main__": build(sys.argv[2]) if sys.argv[1:2] == ["build"] else main()
