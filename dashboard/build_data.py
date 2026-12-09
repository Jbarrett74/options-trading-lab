"""Build the dashboard's data files from the repo ledgers. Run: python3 dashboard/build_data.py"""
import csv, re, json, os
from collections import defaultdict, OrderedDict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dashboard", "data")
os.makedirs(OUT, exist_ok=True)
rows = list(csv.DictReader(open(os.path.join(ROOT, "paper_trading/log.csv"))))

def arm(r):
    s = r["structure"]
    if "SANDBOX" in s: return "sandbox"
    if "RULE SHADOW" in s: return "rule_shadow"
    if "WIDTH" in s: return "width_test"
    if "CREDIT" in s or "credit" in s.lower() and "debit" not in s.lower(): return "credit"
    return "directional"

def num(s):
    m = re.search(r"-?\d+(?:\.\d+)?", s or "")
    return float(m.group()) if m else None

# ---- closed trades
opens = [r for r in rows if r["action"] == "open"]
trades = []
for c in [r for r in rows if r["action"] == "close"]:
    a = arm(c)
    if a == "sandbox": continue
    cands = [o for o in opens if o["ticker"] == c["ticker"] and arm(o) == a and o["date"] <= c["date"]
             and o["structure"].split(" exp ")[-1] == c["structure"].split(" exp ")[-1]
             and (a != "rule_shadow" or o["structure"] == c["structure"])]  # two shadows can share an expiry
    o = cands[-1] if cands else None
    entry = num(o["price"]) if o else None
    if o and a == "directional": entry = round(entry + 0.0008, 4)
    trades.append(OrderedDict(
        trade_id=f"{a[0].upper()}-{c['ticker']}-{(o or c)['date'].replace('-','')}",
        arm=a, ticker=c["ticker"], side=("bearish" if "put" in c["structure"] and a == "directional" else "bullish" if a == "directional" else "short premium"),
        structure=c["structure"].replace("CREDIT ARM: ", ""), opened=(o or {}).get("date", ""), closed=c["date"],
        entry=entry, exit=num(c["price"]), max_loss=float(c["max_loss"]), pnl=float(c["pnl"]),
        return_on_risk=round(float(c["pnl"]) / float(c["max_loss"]), 4),
        exit_reason=c["reason"].split(":")[0].split(".")[0][:40]))
trades.sort(key=lambda t: t["closed"])
for t in trades: t["status"] = "closed"; t["account"] = "paper"

# ---- every other trade: sandbox, open paper spreads, real trades (closed and open)
def row(**k):
    k.setdefault("status", "closed"); k.setdefault("account", "paper")
    ml = k.get("max_loss"); p = k.get("pnl")
    k["return_on_risk"] = round(p / ml, 4) if isinstance(p, (int, float)) and isinstance(ml, (int, float)) and ml else ""
    return OrderedDict((f, k.get(f, "")) for f in list(trades[0].keys()))

sb = [r for r in rows if r["action"] == "close" and "SANDBOX" in r["structure"]]
for c in sb:
    trades.append(row(trade_id="S-SPY-20261118", arm="sandbox", ticker="SPY", side="bearish",
        structure="bear put debit spread 727/726 exp 2026-11-24 (user proposal, paper)", opened="2026-11-18",
        closed=c["date"], entry=0.4408, exit=num(c["price"]), max_loss=float(c["max_loss"]), pnl=float(c["pnl"]),
        exit_reason="Time exit"))

CONS = re.compile(r"([+-]?\d+(?:\.\d+)?) conservative")
def last_mark(prefix):
    m = [r for r in rows if r["action"] == "mark" and r["structure"].startswith(prefix)]
    if not m: return None, None
    x = CONS.search(m[-1]["pnl"]); return (float(x.group(1)) if x else None), m[-1]["date"]

open_paper = [
    ("C-SPY-20261112", "credit", "put credit spread 732/731 exp 2026-12-04", "2026-11-12", 0.0492, 95.08, "CREDIT ARM: put credit spread 1 wide"),
    ("W-SPY-20261112-3", "width_test", "put credit spread 732/729 exp 2026-12-04", "2026-11-12", 0.2592, 274.08, "CREDIT ARM WIDTH TEST: put credit spread 3 wide"),
    ("W-SPY-20261112-5", "width_test", "put credit spread 732/727 exp 2026-12-04", "2026-11-12", 0.4392, 456.08, "CREDIT ARM WIDTH TEST: put credit spread 5 wide 732/727"),
    ("W-SPY-20261113-5", "width_test", "put credit spread 710/705 exp 2026-12-04", "2026-11-13", 0.3392, 466.08, "CREDIT ARM WIDTH TEST: put credit spread 5 wide 710/705 (11/13"),
    ("W-SPY-20261116-5", "width_test", "put credit spread 710/705 exp 2026-12-04", "2026-11-16", 0.4192, 458.08, "CREDIT ARM WIDTH TEST: put credit spread 5 wide 710/705 (11/16"),
]
for tid, a, s, op, cr, ml, pre in open_paper:
    st = [r for r in rows if r["action"] in ("close", "settle") and r["structure"].startswith(pre)]
    if st:
        x = st[-1]
        trades.append(row(trade_id=tid, arm=a, ticker="SPY", side="short premium", structure=s, opened=op, closed=x["date"],
            entry=cr, exit=num(x["price"]), max_loss=ml, pnl=float(x["pnl"]), status="closed",
            exit_reason="Expiry settlement" + (" (provisional)" if "rovisional" in x["price"] else "")))
        continue
    p, d = last_mark(pre)
    trades.append(row(trade_id=tid, arm=a, ticker="SPY", side="short premium", structure=s, opened=op, closed="",
        entry=cr, exit="", max_loss=ml, pnl=p, status="open", exit_reason=f"open, bid/ask mark {d}" if d else "open"))

# paper shadow of the real-money rule (logged by the daily research run; open until a close/settle row exists)
for o in [r for r in rows if r["action"] == "open" and "RULE SHADOW" in r["structure"]]:
    exp = o["structure"].split(" exp ")[-1]
    if any(r["action"] in ("close", "settle") and r["structure"] == o["structure"] and r["ticker"] == o["ticker"]
           and r["date"] >= o["date"] for r in rows):
        continue  # closed shadows come through the closed-trade loop
    mk = [r for r in rows if r["action"] == "mark" and r["structure"] == o["structure"]]
    p = d = None
    if mk:
        x = CONS.search(mk[-1]["pnl"]); p = float(x.group(1)) if x else None; d = mk[-1]["date"]
    trades.append(row(trade_id=f"SH-{o['ticker']}-{o['date'].replace('-','')}", arm="rule_shadow", ticker=o["ticker"],
        side="bearish" if "put" in o["structure"] else "bullish", structure=o["structure"].replace("RULE SHADOW: ", ""),
        opened=o["date"], closed="", entry=round(num(o["price"]) + 0.0008, 4), exit="", max_loss=float(o["max_loss"]),
        pnl=p, status="open", exit_reason=f"open, bid/ask mark {d}" if d else "open (paper shadow)"))

# real account (fills from Robinhood get_option_orders; account ending 8530)
real = [
    ("R-NU-20261105", "NU", "bullish", "12.5 call x2 exp 2026-11-20", "2026-11-05", "2026-11-12", 0.34, 0.27, 68.0, -14.0, "Sold by an agent without approval"),
    ("R-KKR-20261109", "KKR", "bullish", "105 call exp 2026-11-20", "2026-11-09", "2026-11-11", 0.65, 1.30, 65.0, 65.0, "Sold at 1.30 limit"),
    ("R-RGTI-20261111", "RGTI", "bearish", "10.5 put exp 2026-11-20", "2026-11-11", "2026-11-12", 0.23, 0.58, 23.0, 35.0, "Sold at 0.58"),
    ("R-SPY-20261112", "SPY", "bearish", "760/759 put debit spread exp 2026-11-20", "2026-11-12", "2026-11-16", 0.37, 0.81, 37.08, 43.84, "Take profit (user, app)"),
    ("R-SPY-20261201", "SPY", "bullish", "755 call exp 2026-12-04", "2026-12-01", "2026-12-03", 0.31, 0.03, 31.02, -28.04, "Firm time exit"),
    ("R-NVDA-20261112", "NVDA", "bullish", "170/172 call debit spread exp 2026-12-18", "2026-11-12", "2026-12-08", 0.80, 0.04, 80.0, -76.04, "Sold at 0.04 limit (user, 12/8)"),
]
for tid, tk, sd, s, op, cl, en, ex, ml, p, why in real:
    trades.append(row(trade_id=tid, arm="real", account="real", ticker=tk, side=sd, structure=s, opened=op, closed=cl,
        entry=en, exit=ex, max_loss=ml, pnl=p, exit_reason=why))
def last_real(tk, key):
    m = [r for r in rows if r["action"] == "real_check" and r["ticker"] == tk and key in r["structure"]]
    if not m: return None, None
    x = CONS.search(m[-1]["pnl"]); return (float(x.group(1)) if x else None), m[-1]["date"]
for tid, tk, sd, s, op, en, ml, key in [  # open real positions (none since NVDA closed 2026-12-08)
        ]:
    p, d = last_real(tk, key)
    trades.append(row(trade_id=tid, arm="real", account="real", ticker=tk, side=sd, structure=s, opened=op, closed="",
        entry=en, exit="", max_loss=ml, pnl=p, status="open", exit_reason=f"open, bid/ask mark {d}" if d else "open"))

with open(os.path.join(OUT, "trades.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(trades[0].keys())); w.writeheader(); w.writerows(trades)

# ---- daily equity at the conservative (bid/ask) exit (closed paper trades only)
closed_paper = [t for t in trades if t["status"] == "closed" and t["account"] == "paper"]
dates = sorted({r["date"] for r in rows})
cons = re.compile(r"([+-]?\d+(?:\.\d+)?) conservative")
eq = []
for d in dates:
    last = {}
    for r in rows:
        if r["date"] == d and r["action"] == "mark" and arm(r) in ("directional", "credit"):
            m = cons.search(r["pnl"])
            if m: last[(r["ticker"], r["structure"])] = (arm(r), float(m.group(1)))
    closed_today = {(t["ticker"], t["arm"]) for t in closed_paper if t["closed"] == d}
    open_dir = sum(v for (k, (a, v)) in last.items() if a == "directional")
    open_cr = sum(v for (k, (a, v)) in last.items() if a == "credit" and (k[0], "credit") not in closed_today)
    real_dir = sum(t["pnl"] for t in closed_paper if t["arm"] == "directional" and t["closed"] <= d)
    real_cr = sum(t["pnl"] for t in closed_paper if t["arm"] == "credit" and t["closed"] <= d)
    if not last and not any(t["closed"] == d for t in closed_paper): continue
    eq.append(OrderedDict(date=d, directional_realized=round(real_dir, 2), directional_open=round(open_dir, 2),
                          credit_realized=round(real_cr, 2), credit_open=round(open_cr, 2),
                          total=round(real_dir + open_dir + real_cr + open_cr, 2)))
with open(os.path.join(OUT, "equity.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(eq[0].keys())); w.writeheader(); w.writerows(eq)

# ---- width test, P&L per $100 of max loss at mid, last mark of each day
per100 = re.compile(r"([+-]?\d+(?:\.\d+)?) per \$100 risk at mid")
wt = OrderedDict()
for r in rows:
    if r["action"] != "mark": continue
    a = arm(r); s = r["structure"]
    if a not in ("width_test", "credit") or r["ticker"] != "SPY": continue
    m = per100.search(r["reason"])
    if not m: continue
    if a == "credit": label = "1-wide 732/731"
    elif "3 wide" in s: label = "3-wide 732/729"
    elif "732/727" in s: label = "5-wide 732/727"
    elif "11/13" in s: label = "5-wide 710/705 (11/13)"
    elif "11/16" in s: label = "5-wide 710/705 (11/16)"
    else: continue
    wt[(r["date"], label)] = float(m.group(1))
with open(os.path.join(OUT, "width_test.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "spread", "pnl_per_100_risk_mid"])
    for (d, l), v in wt.items(): w.writerow([d, l, v])

# ---- gamma map (latest ALT run)
spots = {"SPY": 721.10, "QQQ": 644.08, "IWM": 271.47}  # 2026-12-07 closing spot used by the 2026-12-07 run
with open(os.path.join(OUT, "gamma.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["ticker", "spot", "expiry", "type", "strike", "open_interest", "gex_alt", "gex_rh"])
    for t in spots:
        for r in csv.DictReader(open(os.path.join(ROOT, f"paper_trading/gex/gex_{t}_2026-12-07.csv"))):
            g = r.get("gex_alt") or ""
            if g == "": continue
            w.writerow([t, spots[t], r["expiry"], r["type"], r["strike"], r["open_interest"], g, r.get("gex_rh") or ""])
# ---- real account: closed trades from STATUS.md / real_trades.csv, open NVDA mark from the latest real_check
real_closed = [
    ["KKR", "105 call exp 2026-11-20", "2026-11-09", "2026-11-11", "closed", "65.00", "65.00", "Robinhood order history"],
    ["RGTI", "10.5 put exp 2026-11-20", "2026-11-11", "2026-11-12", "closed", "35.00", "23.00", "Robinhood order history"],
    ["NU", "12.5 call x2 exp 2026-11-20", "2026-11-05", "2026-11-12", "closed", "-14.00", "68.00", "Robinhood order history (sold by an agent without the user's approval)"],
    ["SPY", "760/759 put debit spread", "2026-11-12", "2026-11-16", "closed", "43.84", "37.08", "paper_trading/real_trades.csv"],
    ["SPY", "755 call exp 2026-12-04", "2026-12-01", "2026-12-03", "closed", "-28.04", "31.02", "paper_trading/real_trades.csv"],
    ["NVDA", "170/172 call debit spread exp 2026-12-18", "2026-11-12", "2026-12-08", "closed", "-76.04", "80.00", "paper_trading/real_trades.csv (order 6b183ae8)"],
]
nv = []  # NVDA 170/172 closed 2026-12-08, now in real_closed
with open(os.path.join(OUT, "real_trades.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["symbol", "structure", "opened", "closed", "status", "pnl", "max_loss", "source"])
    w.writerows(real_closed)
    if nv:
        last = nv[-1]; m = cons.search(last["pnl"])
        status = "closed" if "closed" in last["reason"].lower() and "still open" not in last["reason"].lower() else "open"
        w.writerow(["NVDA", "170/172 call debit spread exp 2026-12-18", "2026-11-12", "", status,
                    f"{float(m.group(1)):.2f}" if m else "not found", last["max_loss"],
                    f"paper_trading/log.csv real_check {last['date']} ({last['price']})"])
# open real SPY 755C (bought 2026-12-01), latest real_check
sp = []  # SPY 755C closed 2026-12-03, now in real_closed
if sp:
    last = sp[-1]; m = cons.search(last["pnl"])
    with open(os.path.join(OUT, "real_trades.csv"), "a", newline="") as f:
        csv.writer(f).writerow(["SPY", "755 call exp 2026-12-04", "2026-12-01", "", "open",
            f"{float(m.group(1)):.2f}" if m else "not found", last["max_loss"],
            f"paper_trading/log.csv real_check {last['date']} ({last['legs']})"])
# ---- real account equity: realized P&L by close date plus open positions at their last bid/ask mark of the day
# (positions, dates and realized P&L from real_closed above and Robinhood order history; marks from real_check rows)
real_pos = [  # name, opened, closed, realized pnl, structure key in real_check rows (None = never marked)
    ("NU 12.5C x2", "2026-11-05", "2026-11-12", -14.00, None),
    ("KKR 105C", "2026-11-09", "2026-11-11", 65.00, None),
    ("RGTI 10.5P", "2026-11-11", "2026-11-12", 35.00, None),
    ("SPY 760/759P", "2026-11-12", "2026-11-16", 43.84, None),
    ("NVDA 170/172C", "2026-11-12", "2026-12-08", -76.04, "REAL: NVDA 170/172"),
    ("SPY 755C", "2026-12-01", "2026-12-03", -28.04, "REAL: SPY 755 call"),
]
rmarks = {}
for r in rows:
    if r["action"] != "real_check": continue
    m = cons.search(r["pnl"])
    if not m: continue
    for nm, *_ , key in real_pos:
        if key and r["structure"].startswith(key): rmarks[(nm, r["date"])] = float(m.group(1))  # last row of the day wins
rdates = sorted({d for p in real_pos for d in p[1:3] if d} | {d for (_, d) in rmarks})
req = []
for d in rdates:
    realized = sum(p[3] for p in real_pos if p[2] and p[2] <= d)
    held = [p for p in real_pos if p[1] <= d and (p[2] is None or p[2] > d)]
    marked = [rmarks[(p[0], d)] for p in held if (p[0], d) in rmarks]
    unmarked = [p[0] for p in held if (p[0], d) not in rmarks]
    req.append(OrderedDict(date=d, realized=round(realized, 2), open_marked=round(sum(marked), 2),
                           total=round(realized + sum(marked), 2), unmarked_open="; ".join(unmarked)))
with open(os.path.join(OUT, "real_equity.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(req[0].keys())); w.writeheader(); w.writerows(req)

print(len(trades), "trades;", len(eq), "equity days;", len(wt), "width points")
print(len(req), "real equity days")
