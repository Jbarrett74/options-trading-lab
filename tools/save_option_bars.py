"""Save one session of SPY 30-minute option bars from the raw Robinhood result in the session logs.

Used by the weekday 5:23pm ET data-save task, so the numbers are copied by code and never retyped.
Steps: (1) SPY close = close of the 20:55Z 5-minute bar. (2) Expiry = the first SPY expiry after the session.
(3) Strikes = the whole dollars just below and above the close, call and put at each, ids from
get_option_instruments. (4) One get_option_historicals call for the 4 ids, 30minute, 14:30Z to 21:00Z.
(5) Run this script, then append the printed manifest line.
The 14:30Z bar is one price and not the range of its half hour: desk/notes/data_quality.md.

python3 tools/save_option_bars.py SESSION EXPIRY CLOSE ID:call:STRIKE ID:put:STRIKE ... [--out FILE]
"""
import csv, glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS = "/root/.claude/projects/*options-trading-lab*/**/*.jsonl"
COLS = "ticker,expiry,type,strike,instrument_id,begins_at,open,high,low,close,volume,interpolated".split(",")


def texts(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, list):
        for x in o:
            yield from texts(x)
    elif isinstance(o, dict):
        for k in ("content", "text"):
            if k in o:
                yield from texts(o[k])


def find(ids, session):
    """Newest raw result in any session log that holds exactly these contracts for this session."""
    best = (None, "")
    first = next(iter(ids))
    for path in glob.glob(LOGS, recursive=True):
        for line in open(path, encoding="utf-8", errors="replace"):
            if first not in line or session not in line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            msg = rec.get("message") if isinstance(rec.get("message"), dict) else {}
            if msg.get("role") != "user" or not isinstance(msg.get("content"), list):
                continue
            for block in msg["content"]:
                if not isinstance(block, dict) or block.get("type") != "tool_result":
                    continue
                for t in texts(block.get("content")):
                    try:
                        d = json.loads(t)
                    except ValueError:
                        continue
                    res = d.get("data", {}).get("results", []) if isinstance(d, dict) else []
                    ok = {r.get("instrument_id") for r in res} == set(ids) and all(
                        r.get("bars") and r["bars"][0]["begins_at"].startswith(session) for r in res)
                    if ok and rec.get("timestamp", "") >= best[1]:
                        best = (d, rec.get("timestamp", ""))
    return best[0]


def main(argv):
    out = None
    if "--out" in argv:
        i = argv.index("--out"); out = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    session, expiry, close = argv[0], argv[1], float(argv[2])
    ids = {a.split(":")[0]: (a.split(":")[1], int(a.split(":")[2])) for a in argv[3:]}
    assert len(ids) == 4 and sorted(v[0] for v in ids.values()) == ["call", "call", "put", "put"], "need 2 calls and 2 puts"
    lo, hi = min(v[1] for v in ids.values()), max(v[1] for v in ids.values())
    assert hi - lo == 1 and lo <= close <= hi, f"strikes {lo}/{hi} do not bracket the close {close}"
    data = find(ids, session)
    if not data:
        sys.exit("raw result not found in the session logs")
    rows, flat, code = [], 0, expiry[2:].replace("-", "")
    for r in data["data"]["results"]:
        typ, k = ids[r["instrument_id"]]
        occ = r["occ_symbol"].split()[-1]
        assert occ == f"{code}{'C' if typ == 'call' else 'P'}{k * 1000:08d}", f"wrong contract {occ}"
        for b in r["bars"]:
            o, h, l, c = (b[x + "_price"] for x in ("open", "high", "low", "close"))
            assert float(l) <= min(float(o), float(c)) and float(h) >= max(float(o), float(c)), b
            assert b["begins_at"].startswith(session), b["begins_at"]
            flat += o == h == l == c
            rows.append(["SPY", expiry, typ, k, r["instrument_id"], b["begins_at"], o, h, l, c,
                         b.get("volume", ""), b.get("interpolated", "not_returned")])
    rows.sort(key=lambda x: (x[3], x[2], x[5]))
    out = out or os.path.join(ROOT, "desk", "lab", "data", "intraday_options", f"{session}_SPY.csv")
    with open(out, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLS)
        w.writerows(rows)
    real = sum(str(x[-1]).lower() != "true" for x in rows)
    print(f"wrote {out}: {len(rows)} rows, {flat} flat bars, not_found {data['data'].get('not_found')}")
    note = f"close {close} (20:55Z bar); {lo}/{hi} C+P exp {expiry}"
    if all(x[-1] == "not_returned" and x[-2] == "" for x in rows):
        note += "; no interpolated flag or volume returned"
    if flat:
        at = " ".join(sorted({x[5][11:16] for x in rows if x[6] == x[7] == x[8] == x[9]}))
        note += f"; {flat} flat bars at {at}Z: one price from that half hour and not its range (data_quality.md)"
    print(f'manifest: {session},SPY,4,{len(rows)},{real},"{note}"')


if __name__ == "__main__":
    main(sys.argv[1:])
