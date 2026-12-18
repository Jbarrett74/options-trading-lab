"""Archive every Robinhood and web pull from this project's Claude session logs into the repo.

Run at the end of every run (daily run, save-bars run, or a chat session):
    python3 tools/archive_pulls.py

What it writes (all gzip, safe to re-run, deduplicated by tool call id):
- data/archive/robinhood/YYYY-MM-DD.jsonl.gz  every Robinhood tool call that day: time, tool, input, full output
- data/archive/web/YYYY-MM-DD.jsonl.gz        every web search / web fetch that day
- data/archive/option_quotes.csv.gz           one row per option quote seen (bid, ask, mark, IV, greeks, OI, volume)
- data/archive/option_instruments.csv.gz      instrument id -> symbol, expiry, type, strike
- data/archive/equity_quotes.csv.gz           one row per stock/ETF quote seen
- data/archive/index.csv                      calls per day and tool

Privacy: the account number is masked to "ending-8530" and account, banking and
credit tools are skipped. The script refuses to write if a known private string survives.
Days are US Eastern dates. Times are UTC as the tools returned them.
"""
import csv, glob, gzip, io, json, os, re, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCH = os.path.join(ROOT, "data", "archive")
LOGS = glob.glob("/root/.claude/projects/*options-trading-lab*/**/*.jsonl", recursive=True)
ET = ZoneInfo("America/New_York")
SKIP = {"get_accounts", "get_bank_accounts", "get_banking_transactions", "get_credit_card_account",
        "get_credit_transactions", "get_crypto_account_onboarding_info", "get_limited_margin_upgrade_info",
        "get_option_level_upgrade_info"}
WEB = {"WebSearch", "WebFetch"}
ACCT = "469488530"
PRIVATE = [ACCT, "barret53", "miamioh"]
# Two wordings seen: "Full output saved to: <path>" and "Output has been saved to <path>."
SAVED = re.compile(r"(?:Full output saved to:|Output has been saved to)\s+(/\S+?)\.?(?=\s|$)")


def mask(s):
    s = s.replace(ACCT, "ending-8530")
    for p in PRIVATE[1:]:
        s = re.sub(re.escape(p), "[redacted]", s, flags=re.I)
    return s


def result_text(c):
    if isinstance(c, str):
        txt = c
    elif isinstance(c, list):
        txt = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
    else:
        txt = json.dumps(c)
    m = SAVED.search(txt)
    if m and os.path.exists(m.group(1)):
        with open(m.group(1), errors="replace") as f:
            txt = f.read()
    return txt


def scan():
    uses, results = {}, {}
    for path in LOGS:
        with open(path, errors="replace") as f:
            for line in f:
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                msg = o.get("message")
                if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
                    continue
                for it in msg["content"]:
                    if not isinstance(it, dict):
                        continue
                    if it.get("type") == "tool_use":
                        uses[it["id"]] = (o.get("timestamp"), it.get("name", ""), it.get("input", {}))
                    elif it.get("type") == "tool_result":
                        results[it.get("tool_use_id")] = result_text(it.get("content"))
    return uses, results


def kind(name):
    if name.startswith("mcp__Robinhood_Trading__"):
        short = name.split("__")[-1]
        return None if short in SKIP else ("robinhood", short)
    if name in WEB:
        return ("web", name)
    return None


def load_day(path):
    out = {}
    if os.path.exists(path):
        with gzip.open(path, "rt") as f:
            for line in f:
                r = json.loads(line)
                out[r["id"]] = r
    return out


def write_gz_text(path, text):
    """Write gzip with mtime 0 and no stored name, and skip the write when the bytes
    are unchanged, so re-runs do not rewrite every old day in git."""
    data = gzip.compress(text.encode("utf-8"), mtime=0)
    if os.path.exists(path):
        with open(path, "rb") as f:
            if f.read() == data:
                return
    with open(path, "wb") as f:
        f.write(data)


def append_rows(path, header, rows, key):
    """Merge rows into a gzip CSV, deduplicated on the key columns."""
    seen, old = set(), []
    if os.path.exists(path):
        with gzip.open(path, "rt", newline="") as f:
            for r in csv.DictReader(f):
                k = tuple(r[c] for c in key)
                if k not in seen:
                    seen.add(k); old.append(r)
    for r in rows:
        k = tuple(str(r.get(c, "")) for c in key)
        if k not in seen:
            seen.add(k); old.append(r)
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=header, extrasaction="ignore")
    w.writeheader(); w.writerows(old)
    write_gz_text(path, buf.getvalue())
    return len(old)


def payload(txt):
    try:
        return json.loads(txt)
    except ValueError:
        return None


def main():
    uses, results = scan()
    days = {}
    oq, oi, eq = [], [], []
    for tid, (ts, name, inp) in uses.items():
        k = kind(name)
        if k is None or tid not in results or not ts:
            continue
        group, tool = k
        t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        day = t.astimezone(ET).date().isoformat()
        out = mask(results[tid])
        rec = {"id": tid, "ts_utc": t.astimezone(timezone.utc).isoformat(), "tool": tool,
               "input": json.loads(mask(json.dumps(inp))), "output": out}
        days.setdefault((group, day), []).append(rec)
        d = payload(out)
        data = d.get("data") if isinstance(d, dict) else None
        if not isinstance(data, dict):
            continue
        if tool == "get_option_quotes":
            for r in data.get("results", []):
                q = r.get("quote") or {}
                if q.get("instrument_id"):
                    oq.append({c: q.get(c, "") for c in OQ})
        elif tool == "get_option_instruments":
            for r in data.get("instruments", []):
                oi.append({"id": r.get("id"), "symbol": r.get("chain_symbol"), "expiration_date": r.get("expiration_date"),
                           "type": r.get("type"), "strike": r.get("strike_price"), "state": r.get("state")})
                q = r.get("quote") or {}
                if q.get("updated_at", "").startswith("20"):
                    oq.append({"instrument_id": r.get("id"), **{c: q.get(c, "") for c in OQ if c != "instrument_id"}})
        elif tool == "get_equity_quotes":
            for r in data.get("results", []):
                q = r.get("quote") or {}
                if q.get("symbol"):
                    eq.append({c: q.get(c, "") for c in EQ})
    for p in PRIVATE:
        for recs in days.values():
            for r in recs:
                if p.lower() in json.dumps(r).lower():
                    sys.exit(f"refusing to write: private string found in {r['tool']} {r['id']}")
    counts = []
    for (group, day), recs in sorted(days.items()):
        os.makedirs(os.path.join(ARCH, group), exist_ok=True)
        path = os.path.join(ARCH, group, f"{day}.jsonl.gz")
        allr = load_day(path)
        for r in recs:
            allr[r["id"]] = r
        write_gz_text(path, "".join(json.dumps(r) + "\n"
                                    for r in sorted(allr.values(), key=lambda r: r["ts_utc"])))
        by = {}
        for r in allr.values():
            by[r["tool"]] = by.get(r["tool"], 0) + 1
        for tool, n in sorted(by.items()):
            counts.append({"date": day, "group": group, "tool": tool, "calls": n})
    os.makedirs(ARCH, exist_ok=True)
    n_oq = append_rows(os.path.join(ARCH, "option_quotes.csv.gz"), OQ, oq, ["instrument_id", "updated_at"])
    n_oi = append_rows(os.path.join(ARCH, "option_instruments.csv.gz"), ["id", "symbol", "expiration_date", "type", "strike", "state"], oi, ["id"])
    n_eq = append_rows(os.path.join(ARCH, "equity_quotes.csv.gz"), EQ, eq, ["symbol", "venue_last_trade_time"])
    idx = os.path.join(ARCH, "index.csv")
    old = []
    if os.path.exists(idx):
        with open(idx, newline="") as f:
            old = [r for r in csv.DictReader(f)]
    keep = {(r["date"], r["group"], r["tool"]): r for r in old}
    for r in counts:
        keep[(r["date"], r["group"], r["tool"])] = r
    with open(idx, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date", "group", "tool", "calls"])
        w.writeheader(); w.writerows(sorted(keep.values(), key=lambda r: (r["date"], r["group"], r["tool"])))
    print(f"days {len({d for _, d in days})}, calls {sum(len(v) for v in days.values())}, "
          f"option quote rows {n_oq}, instruments {n_oi}, equity quote rows {n_eq}")


OQ = ["instrument_id", "updated_at", "bid_price", "ask_price", "mark_price", "bid_size", "ask_size", "implied_volatility",
      "delta", "gamma", "theta", "vega", "rho", "open_interest", "volume", "previous_close_price", "previous_close_date"]
EQ = ["symbol", "venue_last_trade_time", "last_trade_price", "bid_price", "ask_price", "previous_close", "adjusted_previous_close",
      "previous_close_date"]

if __name__ == "__main__":
    main()
