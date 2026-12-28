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

Privacy: account numbers are masked to "ending-NNNN" (last 4 digits) and account, banking,
credit and account-security tools are skipped. No account number or private name is stored in this file: account
numbers are learned at run time from the session logs (account_number fields), and the user's
private name tokens are checked by SHA-256 only. The script refuses to write if any of them survives.
A call that lists three or more tickers held in the user's other accounts is skipped too (the tickers are
learned at run time and never written), and so is every id in data/archive/withheld_ids.txt.
Days are US Eastern dates. Times are UTC as the tools returned them.
"""
import csv, functools, glob, gzip, hashlib, io, json, os, re, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCH = os.path.join(ROOT, "data", "archive")
LOGS = glob.glob("/root/.claude/projects/*options-trading-lab*/**/*.jsonl", recursive=True)
ET = ZoneInfo("America/New_York")
SKIP = {"get_accounts", "get_bank_accounts", "get_banking_transactions", "get_credit_card_account",
        "get_credit_transactions", "get_crypto_account_onboarding_info", "get_limited_margin_upgrade_info",
        "get_option_level_upgrade_info", "get_trade_approval_setting", "get_trade_approvals",
        "decline_trade_approval",
        "get_portfolio"}   # account value and cash: not for a public repo, and no tool reads them
TRADING_ACCOUNT = "8530"   # last 4 digits. Calls about any other account are never saved: this repo is public.
WEB = {"WebSearch", "WebFetch"}
# SHA-256 of lower-case private tokens (the user's email handle and school label). The plain
# strings are kept out of the repo on purpose. Matching tokens are replaced with "[redacted]".
PRIVATE_SHA = {"317e918e4ee5313a9c19c9de84c075e33a6017cd6e63ac92c4f337ff15160df8",
               "f831c3a29d05f41f18e811d354c1e6f60be815534a2f71a17c426527f09eb1b3"}
PRIVATE_LENS = {8, 7}
TOKEN = re.compile(r"[A-Za-z0-9]{%d,}" % min(PRIVATE_LENS))      # shorter words cannot hold a private token
ACCT_FIELD = re.compile(r'((?:\\)?"(?:rhs_)?account_number(?:\\)?"\s*:\s*(?:\\)?")(\d{5,12})')
# Broker setting on order reviews. The value is dropped, null keeps the JSON valid.
SETTING = re.compile(r'(\\*"customer_approval_required\\*"\s*:\s*)(?:true|false)')
KNOWN_ACCTS = set()   # filled by scan() from account_number fields seen in the logs
HELD = set()          # tickers in the user's other accounts, filled by main(). Never print or write these.
WITHHELD = os.path.join(ARCH, "withheld_ids.txt")   # single calls left out by hand
# Two wordings seen: "Full output saved to: <path>" and "Output has been saved to <path>."
SAVED = re.compile(r"(?:Full output saved to:|Output has been saved to)\s+(/\S+?)\.?(?=\s|$)")


@functools.lru_cache(maxsize=None)            # the same words come up thousands of times
def _private_spans(tok):
    """(start, end) of every private token inside tok, matched case-insensitively anywhere in the
    token (the old plain-text check matched substrings, so this keeps that behavior)."""
    low, out = tok.lower(), []
    for n in PRIVATE_LENS:
        for i in range(len(low) - n + 1):
            if hashlib.sha256(low[i:i + n].encode()).hexdigest() in PRIVATE_SHA:
                out.append((i, i + n))
    return sorted(out)


def _redact(tok):
    spans = _private_spans(tok) if len(tok) >= min(PRIVATE_LENS) else []
    if not spans:
        return tok
    out, pos = [], 0
    for a, b in spans:
        if a < pos:          # overlapping hit: extend the redaction already written
            pos = max(pos, b)
            continue
        out.append(tok[pos:a] + "[redacted]")
        pos = b
    return "".join(out) + tok[pos:]


def learn_accounts(text):
    """Remember every account number that appears in an account_number field."""
    for m in ACCT_FIELD.finditer(text) if "account_number" in text else ():
        if len(m.group(2)) >= 8:      # shorter ones are made-up test numbers, and they turn up inside real volumes
            KNOWN_ACCTS.add(m.group(2))


def whole(n):
    """The number n standing alone, not as part of a longer one."""
    return re.compile(rf"(?<!\d){n}(?!\d)")


def mask(s):
    # The plain "in" checks only save time: these patterns cannot match without that text.
    for n in sorted(KNOWN_ACCTS, key=len, reverse=True):
        if n in s:
            s = whole(n).sub("ending-" + n[-4:], s)
    if "account_number" in s:
        s = ACCT_FIELD.sub(lambda m: m.group(1) + "ending-" + m.group(2)[-4:], s)
    if "customer_approval_required" in s:
        s = SETTING.sub(lambda m: m.group(1) + "null", s)
    return TOKEN.sub(lambda m: _redact(m.group(0)), s) if private_word(s) else s


def private_word(s):
    """True when a private token is anywhere in s. Each different word is looked at once."""
    return any(_private_spans(t) for t in set(TOKEN.findall(s)))


def fields(s):
    """Account numbers and the approval setting left in s."""
    out = [f"account number ending {n[-4:]}" for n in KNOWN_ACCTS if n in s and whole(n).search(s)]
    if "account_number" in s and ACCT_FIELD.search(s):
        out.append("unmasked account_number field")
    if "customer_approval_required" in s and SETTING.search(s):
        out.append("broker approval setting")
    return out


def leaks(s):
    """Reasons a masked string must not be written (empty list when clean)."""
    return fields(s) + (["private name token"] if private_word(s) else [])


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
                        learn_accounts(json.dumps(it.get("input", {})))
                    elif it.get("type") == "tool_result":
                        results[it.get("tool_use_id")] = result_text(it.get("content"))
                        learn_accounts(results[it.get("tool_use_id")])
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
    """Write gzip with mtime 0 and no stored name, and only when the text changed, so re-runs
    do not pack every old day again."""
    raw = text.encode("utf-8")
    if os.path.exists(path):
        with open(path, "rb") as f:
            if gzip.decompress(f.read()) == raw:
                return
    with open(path, "wb") as f:
        f.write(gzip.compress(raw, mtime=0))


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


def other_account(inp):
    """True when a call names an account that is not the trading account."""
    if not isinstance(inp, dict):
        return False
    return any(str(inp[k])[-4:] != TRADING_ACCOUNT for k in ("account_number", "rhs_account_number") if inp.get(k))


def learn_held(name, inp, txt):
    """Remember what another account holds."""
    if name.endswith("get_equity_positions") and other_account(inp):
        d = payload(txt)
        d = d.get("data") if isinstance(d, dict) else None
        HELD.update(p["symbol"].upper() for p in (d or {}).get("positions", []) if p.get("symbol"))


def shows_holdings(inp):
    """True when one call lists three or more tickers from another account."""
    syms = inp.get("symbols") if isinstance(inp, dict) else None
    return isinstance(syms, list) and len({str(x).upper() for x in syms} & HELD) >= 3


def withheld():
    if not os.path.exists(WITHHELD):
        return set()
    with open(WITHHELD) as f:
        return {l.strip() for l in f if l.strip() and not l.startswith("#")}


def main():
    uses, results = scan()
    for tid, (_, name, inp) in uses.items():
        learn_held(name, inp, results.get(tid, ""))
    out_ids = withheld()
    days = {}
    oq, oi, eq = [], [], []
    for tid, (ts, name, inp) in uses.items():
        k = kind(name)
        if k is None or tid not in results or not ts or tid in out_ids or other_account(inp) or shows_holdings(inp):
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
    counts, text = [], {}
    for (group, day), recs in sorted(days.items()):           # check every row of every day first, then write
        path = os.path.join(ARCH, group, f"{day}.jsonl.gz")
        allr = {i: r for i, r in load_day(path).items()
                if r.get("tool") not in SKIP and i not in out_ids and not shows_holdings(r.get("input"))}
        for r in recs:
            allr[r["id"]] = r
        lines = {}
        for i, r in allr.items():
            line, out = json.dumps(r), r.get("output")
            bad = leaks(line)
            if isinstance(out, str) and (bad or fields(out)):  # days saved before a mask existed
                r["output"] = mask(out)
                line = json.dumps(r)
                bad = leaks(line)
            lines[i] = line
            if bad:
                sys.exit(f"refusing to write: {', '.join(bad)} in {path} {r['tool']} {r['id']}")
        text[path] = "".join(lines[r["id"]] + "\n" for r in sorted(allr.values(), key=lambda r: r["ts_utc"]))
        by = {}
        for r in allr.values():
            by[r["tool"]] = by.get(r["tool"], 0) + 1
        for tool, n in sorted(by.items()):
            counts.append({"date": day, "group": group, "tool": tool, "calls": n})
    for path, t in text.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write_gz_text(path, t)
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
