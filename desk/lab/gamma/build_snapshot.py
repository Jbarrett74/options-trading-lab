#!/usr/bin/env python3
"""Join Robinhood option instrument ids with their quotes into a chain snapshot CSV for gamma_check.py.

Inputs (see PULL.md):
  --ids    one or more text files, one contract per line:  id,YYYY-MM-DD,call|put,strike
           (written by the run from each get_option_instruments page)
  --quotes one or more files from get_option_quotes:
           * .json / .txt : the tool's saved output ({"data":{"results":[{"quote":{...}}]}}),
                            as persisted by the harness when the reply is large
           * .csv         : id,bid,ask,iv,gamma,open_interest[,updated_at] for small replies that
                            came back inline and had to be copied by hand
  --out    snapshot path, e.g. desk/lab/gamma/snapshots/SPY_2026-12-14_0957.csv

Checks: every id must have a quote and every quote an id (duplicates are fine), else it exits 1
and names what is missing. It never fills a missing quote.
"""
import argparse
import csv
import json
import sys

HEADER = ["expiry", "type", "strike", "gamma", "open_interest", "bid", "ask", "iv", "updated_at_utc"]


def read_ids(paths):
    ids = {}
    for p in paths:
        for line in open(p):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            i, exp, typ, k = [s.strip() for s in line.split(",")[:4]]
            typ = {"c": "call", "p": "put"}.get(typ.lower(), typ.lower())
            ids[i] = (exp, typ, float(k))
    return ids


def read_quotes(paths):
    q = {}
    for p in paths:
        if p.endswith(".csv"):
            for r in csv.reader(open(p)):
                if not r or r[0].startswith("#") or r[0] == "id":
                    continue
                q[r[0].strip()] = dict(bid=r[1], ask=r[2], iv=r[3], gamma=r[4], oi=r[5],
                                       updated=(r[6] if len(r) > 6 else ""))
        else:
            for x in json.load(open(p))["data"]["results"]:
                z = x["quote"]
                q[z["instrument_id"]] = dict(bid=z.get("bid_price"), ask=z.get("ask_price"),
                                             iv=z.get("implied_volatility"), gamma=z.get("gamma"),
                                             oi=z.get("open_interest"), updated=z.get("updated_at") or "")
    return q


def num(s, fmt="%g"):
    return "" if s in (None, "") else fmt % float(s)


def build(ids, quotes):
    missing_q = sorted(set(ids) - set(quotes))
    missing_i = sorted(set(quotes) - set(ids))
    rows = []
    for i, (exp, typ, k) in ids.items():
        if i not in quotes:
            continue
        z = quotes[i]
        rows.append([exp, typ, "%g" % k, num(z["gamma"]), int(float(z["oi"] or 0)),
                     num(z["bid"], "%.2f"), num(z["ask"], "%.2f"), num(z["iv"]), (z["updated"] or "")[:19]])
    rows.sort(key=lambda r: (r[0], r[1], float(r[2])))
    return rows, missing_q, missing_i


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", nargs="+", required=True)
    ap.add_argument("--quotes", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows, mq, mi = build(read_ids(a.ids), read_quotes(a.quotes))
    if mq or mi:
        print("ids without a quote: %d %s" % (len(mq), mq[:5]), file=sys.stderr)
        print("quotes without an id: %d %s" % (len(mi), mi[:5]), file=sys.stderr)
        return 1
    with open(a.out, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(HEADER)
        w.writerows(rows)
    blank = sum(1 for r in rows if r[3] == "")
    print("wrote %s: %d contracts, %d without gamma (gamma_check fills them)" % (a.out, len(rows), blank))
    return 0


if __name__ == "__main__":
    sys.exit(main())
