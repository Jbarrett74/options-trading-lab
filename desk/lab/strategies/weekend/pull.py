"""Builds the two small input files of the weekend test from saved Robinhood answers. No typing of dates or prices by hand.
    python3 pull.py ADJUSTED.json     the saved answer of get_equity_historicals for SPY, QQQ, IWM, day bars, adjustment_type all
Writes exdiv.csv (days a fund went ex-dividend) and pairs.csv.gz (daily closes of the earnings_run calls and puts)."""
import csv, gzip, json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 4))


def payload(t): return json.JSONDecoder().raw_decode(t[t.index('{"data"'):])[0]["data"]


def exdiv(path):
    out = []
    for x in payload(open(path).read())["results"]:
        a = pd.Series({b["begins_at"][:10]: float(b["close_price"]) for b in x["bars"] if not b.get("interpolated")})
        p = pd.read_csv(f"{ROOT}/desk/lab/data/{x['symbol'].lower()}_daily.csv").set_index("date").close; j = a.index.intersection(p.index); d = 100 * (p[j] - a[j]).diff() / p[j]
        out += [(x["symbol"], k, round(v, 3)) for k, v in d[d.abs() >= .05].items()]
    return pd.DataFrame(out, columns=["ticker", "date", "percent"])


def pairs():
    c = pd.read_csv(f"{ROOT}/desk/lab/strategies/earnings_run/pull/contracts.csv"); want = {**{i: (e, "call") for e, i in zip(c.event, c.call_id)}, **{i: (e, "put") for e, i in zip(c.event, c.put_id)}}; got = {}
    for line in gzip.open(f"{ROOT}/data/archive/robinhood/2026-12-27.jsonl.gz", "rt"):
        if '"get_option_historicals"' not in line[:300]: continue
        r = json.loads(line)
        if r["input"].get("interval") != "day" or '{"data"' not in r["output"]: continue
        for x in payload(r["output"])["results"]:
            if x["instrument_id"] in want:
                for b in x["bars"]:
                    if not b.get("interpolated"): got[(*want[x["instrument_id"]], b["begins_at"][:10])] = float(b["close_price"])
    return pd.DataFrame([(*k, v) for k, v in sorted(got.items())], columns=["event", "type", "date", "close"])


if __name__ == "__main__":
    e = exdiv(sys.argv[1]); e.to_csv(f"{HERE}/exdiv.csv", index=False); p = pairs(); p.to_csv(f"{HERE}/pairs.csv.gz", index=False)
    print(e.groupby("ticker").size().to_dict(), "days"); print(e.groupby(["ticker", e.date.str[5:7]]).size().unstack(fill_value=0).to_string()); print("pairs", p.event.nunique(), "events", len(p), "closes", p.date.min(), p.date.max())
