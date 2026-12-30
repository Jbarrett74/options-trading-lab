"""Odds for one bought call or put with a +50% sale, from the stock's own past moves. No broker calls.

    python3 tools/idea_odds.py --saved [--log desk/ideas.csv --pick 1]                  daily run, see tools/idea_candidates.py
    python3 tools/idea_odds.py --saved --closing                                        market shut: a plan from the closing quotes
    python3 tools/idea_odds.py --cands cands.json [--bars pull1.json ...] [--now TIME]

--saved judges every stock or fund option quoted in the last 20 minutes, from the pulls saved by tools/archive_pulls.py, after
leaving out those over the $60 limit, with a wide bid/ask gap or little open interest (paper_trading/real_rules.json).
SPY, QQQ, IWM and any fund not in FUNDS below need --cands.
--closing does the same with the option and stock prices of the last close, as if bought then. Nothing from it is logged or ordered.
cands.json: [{"symbol": "NU", "kind": "call", "strike": 13.5, "expiry": "2027-01-15", "sell_by": "2027-01-12",
              "spot": 13.255, "bid": 0.35, "ask": 0.38, "id": "contract id"}]
For a fund add "earnings": "none". For a stock the past and next report dates come from the saved get_earnings_results
pull (run tools/archive_pulls.py first), and without them it is not judged. A report on or before the last sale day is
refused, because implied volatility drops after a report and this tool holds it still. For the same reason past windows
with a report in them are left out: their jumps are not in the price of an option that covers no report.
bars: saved get_equity_historicals output (daily, adjustment_type split, five years when the stock has them). Left out,
all such pulls saved today are used.

Buys at the ask, sells at the bid, $0.04 fees each way, implied volatility held where it is now. For every past
window with the same number of sessions: would the stock's best daily price have lifted the bid to +50%? If not, sell
at the last close. The rest of today is not counted, which is on the strict side. For a trade that is sold today, set "sell_by"
to today: only the part of a daily move that usually comes after this time of day is counted then (REST below). Four versions: all years and the last three, each with and without the stock's own drift.
"closes" repeats that on closing prices only, the harsh case. "at today's volatility" repeats the four with every past
window shrunk or stretched to how wild the stock is now, so old wild years cannot flatter a stock that has calmed down.
TAKE needs all eight averages above $0, and the stock's last 20 and 60 sessions at least as wild as the option price
implies, not counting report days and the single biggest day. Anything else is SKIP. TAKE is not a proven edge
(desk/results/idea_odds_check.md), and it cannot see why an option is cheap: read the news first, a stock being bought
out looks cheap too. Options that looked cheap against the stock's own swings paid no better than others from 2011 to 2026
(desk/results/closest_kinds.md, test 5), so the average quoted for a TAKE is too kind, and the output says so.
"tell the user" is the worst of the eight.
Sessions from 12/24 to 12/31 count 65% of a normal move, because that is how quiet they were from 2022 to 2025.
"No drift" is the version that is harder on the trade: for a call the average price stays flat, for a put the average
log price does, which lets the price itself creep up (both in desk/results/idea_odds_check.md).
--log writes the picked idea (1 is the top one) to the log once a day, which later shows whether these ideas make money.
--said SKIP records that the user was told SKIP although the tool said TAKE, because of an open trade or a pause.
Dividends: when a stock goes ex-dividend after today and by expiry, the payment comes out of the stock price first, using the
date and amount in the newest saved get_equity_fundamentals pull. Without one the output says "dividend not checked".
Time value is counted in market days, a day without a session as 0.2 of one, as at real prices (desk/results/odds_clock.md). Before
12/30/2026 the tool counted calendar days, so ideas logged up to then carry slightly different numbers.
Not modeled: changing implied volatility, holidays inside past windows, and the luck in picking the best
of several ideas, which flatters whatever comes out on top.
"""
import argparse, csv, glob, gzip, json, math, os, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pandas_market_calendars as mcal
from scipy.stats import norm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "skills", "position-sizer", "scripts")]
from position_sizer import SizingParameters, calculate_kelly  # noqa: E402
from quant.formulas import implied_vol  # noqa: E402

ET, RATE, FEE = ZoneInfo("America/New_York"), 0.037, 0.04
OFF = 0.2      # what a day without a session costs an option, against a market day (desk/results/odds_clock.md)
QUIET = 0.65  # size of a daily move from 12/24 to 12/31 against a normal day
# Share of a normal daily move still ahead at each hour (ET). From the open to the close: 155 stocks, three years (0.83). The fall
# during the day: SPY 5-minute bars, April to December 2026.
REST = ((9.5, .83), (10 + 1 / 6, .73), (11, .60), (12, .50), (13, .40), (14, .33), (15, .27), (16, 0))
ARCHIVE = os.path.join(ROOT, "data", "archive")
# Plain funds worth over $10 billion on 2026-12-23 (the risk gate checks the size again). They report no earnings. Broad
# stock indexes, which fight the open IWM trades, and funds that run on borrowed money are left out on purpose.
FUNDS = {"GDX", "HYG", "IAU", "IBIT", "SLV", "TLT", "XLE", "XLF", "XLP", "XLU"}


def price(kind, S, K, T, v):
    T = max(T, 1e-6)
    q = v * math.sqrt(T)
    d1 = (np.log(np.asarray(S, float) / K) + (RATE + v * v / 2) * T) / q
    if kind == "call":
        return S * norm.cdf(d1) - K * math.exp(-RATE * T) * norm.cdf(d1 - q)
    return K * math.exp(-RATE * T) * norm.cdf(q - d1) - S * norm.cdf(-d1)


def payload(t):
    return json.JSONDecoder().raw_decode(t[t.index('{"data"'):])[0]["data"]


def saved(tool, now):
    """[(time, input, data)] for one Robinhood tool from today's saved pulls, oldest first."""
    out, f = [], os.path.join(ARCHIVE, "robinhood", f"{now.astimezone(ET).date()}.jsonl.gz")
    for line in gzip.open(f, "rt") if os.path.exists(f) else ():
        if f'"tool": "{tool}"' in line[:300]:
            r = json.loads(line)
            try:
                row = (datetime.fromisoformat(r["ts_utc"]), r["input"], payload(r["output"]))
            except (KeyError, TypeError, ValueError):
                continue                                      # an error message, not data
            out += [row] if row[0] <= now else []
    return sorted(out, key=lambda x: x[0])


def saved_bars(now):
    return join_bars(d["results"] for _, i, d in saved("get_equity_historicals", now) if i.get("interval") == "day"
                     and i.get("adjustment_type", "split") == "split" and i.get("bounds", "regular") == "regular")


def load_bars(paths):
    return join_bars(payload(open(p).read())["results"] for p in paths)


def join_bars(pulls):
    out = {}
    for d in pulls:
        for r in d:
            b = [x for x in r["bars"] if not x.get("interpolated")]
            f = pd.DataFrame({k: [float(x[k + "_price"]) for x in b] for k in ("high", "low", "close")},
                             index=pd.to_datetime([x["begins_at"][:10] for x in b]))
            f = pd.concat([out[r["symbol"]], f]) if r["symbol"] in out else f
            out[r["symbol"]] = f[~f.index.duplicated(keep="last")].sort_index()
    return out


def load_reports(folder=os.path.join(ROOT, "data", "archive", "robinhood"), files=10):
    """{symbol: report dates} from the newest saved get_earnings_results pull of each stock."""
    out = {}
    for f in sorted(glob.glob(os.path.join(folder, "*.jsonl.gz")))[-files:]:
        for line in gzip.open(f, "rt"):
            if '"get_earnings_results"' in line[:300]:
                r = json.loads(line)
                try:
                    days = {x["report"]["date"] for x in json.loads(r["output"])["data"]["results"] if (x.get("report") or {}).get("date")}
                except (KeyError, TypeError, ValueError):
                    continue
                if days:
                    out[r["input"]["symbol"]] = sorted(days)
    return out


def load_dividends(folder=os.path.join(ROOT, "data", "archive", "robinhood"), files=10):
    """{symbol: (ex-date or None, dollars a share)} from the newest saved get_equity_fundamentals pull of each stock."""
    out = {}
    for f in sorted(glob.glob(os.path.join(folder, "*.jsonl.gz")))[-files:]:
        for line in gzip.open(f, "rt"):
            if '"get_equity_fundamentals"' in line[:300]:
                try:
                    rows = payload(json.loads(line)["output"])["results"]
                except (KeyError, TypeError, ValueError):
                    continue
                for x in rows:
                    if x and x.get("symbol") and "ex_dividend_date" in x:
                        out[x["symbol"]] = (x["ex_dividend_date"], float(x.get("dividend_per_share") or 0))
    return out


def report_days(bars, reports):
    """Marks the sessions a report may have moved. Robinhood lists about two years of dates: each takes out its own session
    and the next. Older ones are taken to come 52 weeks earlier each year, and take out the biggest day within 10 days."""
    ix, out = bars.index, np.zeros(len(bars), bool)
    size, first = np.abs(np.log(bars["close"]).diff().fillna(0).values), min(reports)
    for d in reports:
        if d >= ix[0]:
            out[ix.searchsorted(d):][:2] = True
        for back in range(1, 30):
            t = d - pd.Timedelta(days=364 * back)
            lo, hi = ix.searchsorted(t - pd.Timedelta(days=10)), ix.searchsorted(t + pd.Timedelta(days=10), side="right")
            if t < first - pd.Timedelta(days=45) and hi > lo:
                out[lo + int(size[lo:hi].argmax())] = True
    return out


def sell_day(expiry):
    """The last day to sell: three sessions before expiry."""
    e = datetime.fromisoformat(str(expiry)).date()
    return mcal.get_calendar("NYSE").schedule(start_date=e - timedelta(days=15), end_date=e).index[-4].date()


def last_close(now):
    """(is the market open?, the time of the last session close)."""
    d = now.astimezone(ET).date()
    s = mcal.get_calendar("NYSE").schedule(start_date=d - timedelta(days=12), end_date=d)
    return any(a <= now < b for a, b in zip(s["market_open"], s["market_close"])), max(t.to_pydatetime() for t in s["market_close"] if t <= now)


def rules():
    with open(os.path.join(ROOT, "paper_trading", "real_rules.json")) as f:
        return json.load(f)


def saved_cands(now, minutes=20, close=None):
    """(candidates, reasons for those left out) from the option and stock quotes saved in the last 20 minutes,
    or with close, from today's saved quotes that carry the prices of that session close."""
    R, at = rules(), close or now
    with gzip.open(os.path.join(ARCHIVE, "option_instruments.csv.gz"), "rt", newline="") as f:
        facts = {r["id"]: r for r in csv.DictReader(f)}
    newest = lambda tool, key: {r["quote"][key]: r["quote"] for _, _, d in saved(tool, now) for r in d["results"] if r.get("quote")}
    stocks, out, left = newest("get_equity_quotes", "symbol"), [], []
    for k, q in newest("get_option_quotes", "instrument_id").items():
        t, c = datetime.fromisoformat(q["updated_at"]), facts.get(k)
        if at - t > timedelta(minutes=minutes) or not c or c["symbol"] in R["allowed_tickers"]:
            continue
        s, bid, ask = stocks.get(c["symbol"]), float(q["bid_price"]), float(q["ask_price"])
        sb, sa = (float(s.get(x) or 0) for x in ("bid_price", "ask_price")) if s else (0, 0)
        seen = s and (s.get("venue_last_trade_time") if close else s["venue_bid_time"] if sb > 0 and sa > 0 else None)   # an empty bid is no price
        name, cost, gap = f"{c['symbol']} {float(c['strike']):g} {c['type']}", 100 * ask + 2 * FEE, 200 * (ask - bid) / (ask + bid) if ask else 200
        why = (f"costs ${cost:.2f}" if cost > R["sleeves"]["small"]["max_loss"] else f"gap {gap:.1f}%" if bid <= 0 or gap > R["other_tickers"]["max_option_gap_pct"] + 1e-9
               else f"open interest {q['open_interest']}" if q["open_interest"] < R["other_tickers"]["min_open_interest"]
               else "no stock price from that time" if not seen or abs((close or t) - datetime.fromisoformat(seen)) > timedelta(minutes=20 if close else 5) else "")
        if why:
            left.append(f"{name} ({why})")
            continue
        out.append({"symbol": c["symbol"], "kind": c["type"], "strike": float(c["strike"]), "expiry": c["expiration_date"], "bid": bid, "ask": ask,
                    "sell_by": str(sell_day(c["expiration_date"])), "spot": float(s["last_trade_price"]) if close else (sb + sa) / 2, "id": k, "earnings": "none" if c["symbol"] in FUNDS else None})
    return out, left


def usual_vol(r, n):
    """Daily volatility over each stretch of n sessions, without report days (nan in r) and without its biggest day."""
    out = np.full(len(r), np.nan)
    w = np.lib.stride_tricks.sliding_window_view(r, n).copy()
    w[np.arange(len(w)), np.where(np.isnan(w), -1, np.abs(w)).argmax(1)] = np.nan
    few = np.isfinite(w).sum(1) < 0.7 * n
    w[few] = 0.0
    out[n - 1:] = np.where(few, np.nan, np.nanstd(w, axis=1, ddof=1))
    return out


def windows(c, bars, days, years, drift, closes, scale=False):
    """(share that hit the sale price, average dollars, average of the misses, number of windows).
    scale stretches or shrinks each past window to today's volatility (root of the mean of the 20 and 60 session variances)."""
    call, n, out, r = c["kind"] == "call", len(days), c["reported"], c["moves"]
    vol = np.sqrt((usual_vol(r, 20) ** 2 + usual_vol(r, 60) ** 2) / 2)
    cl, ext = bars["close"].values, bars["close" if closes else ("high" if call else "low")].values
    st, sofar = np.arange(len(cl) - n), np.concatenate([[0], np.cumsum(out)])
    ok = sofar[st + n + 1] == sofar[st + 1]                   # no report between the window's first and last close
    if years is not None:
        ok &= np.asarray(bars.index[st] >= bars.index[-1] - pd.DateOffset(years=years))
    if scale:
        ok &= np.isfinite(vol[st])
    st = st[ok]
    if len(st) < 100:
        return None
    a = float(np.nanmean(r[st[0] + 1:]))
    with np.errstate(divide="ignore", invalid="ignore"):
        k = np.nan_to_num(np.clip(vol[-1] / vol[st], 1 / 3, 3), nan=1.0) if scale else 1.0
    hit, half, size, moved = np.zeros(len(st), bool), (c["ask"] - c["bid"]) / 2, c.get("size") or [1.0] * n, np.zeros(len(st))
    creep = 0.0 if drift or not call else math.log(np.mean([np.exp(k * (np.log(cl[st + j] / cl[st + j - 1]) - a)) for j in range(1, n + 1)]))
    for j, day in enumerate(days, 1):
        best, moved = (moved + size[j - 1] * (k * (np.log(x[st + j] / cl[st + j - 1]) - a) - creep) for x in (ext, cl))
        best, end = ((c["spot"] - c.get("paid", 0)) * np.exp(m + (a * j if drift else 0)) for m in (best, moved))
        hit |= price(c["kind"], best, c["strike"], c["T"] - day, c["iv"]) - half >= c["sale"] - 1e-9
    last = np.floor(np.maximum(price(c["kind"], end, c["strike"], c["T"] - days[-1], c["iv"]) - half, 0) * 100 + 1e-9) / 100
    res = np.where(hit, 100 * (c["sale"] - c["ask"]) - 2 * FEE, 100 * (last - c["ask"]) - FEE - FEE * (last > 0))
    return hit.mean(), res.mean(), res[~hit].mean() if (~hit).any() else float("nan"), len(st)


def fair_chance(c, days, paths=40000, seed=1):
    """(chance the bid reaches c["sale"] by the last day, average price when it does not) if the option is fairly priced: random
    moves at its own implied volatility and no view on direction. days: years from now to each session close. Crossings between
    two closes are counted with the Brownian bridge formula."""
    call, v, half, rng = c["kind"] == "call", c["iv"], (c["ask"] - c["bid"]) / 2, np.random.default_rng(seed)
    grid = np.exp(np.linspace(math.log(c["spot"] / 6), math.log(c["spot"] * 6), 4001))

    def line(t):                                              # log of the stock price at which the bid is the sale price
        p = price(c["kind"], grid, c["strike"], c["T"] - t, v) - half
        return math.log(float(np.interp(c["sale"], p, grid) if call else np.interp(-c["sale"], -p, grid)))

    x, still, t0, b0 = np.full(paths, math.log(c["spot"] - c.get("paid", 0))), np.ones(paths), 0.0, line(0.0)
    for t in days:
        dt, b1 = t - t0, line(t)
        y = x + (RATE - v * v / 2) * dt + v * math.sqrt(dt) * rng.standard_normal(paths)
        g0, g1 = ((b0 - x), (b1 - y)) if call else ((x - b0), (y - b1))
        still *= np.where((g0 > 0) & (g1 > 0), 1 - np.exp(np.minimum(-2 * g0 * g1 / (v * v * dt), 0)), 0.0)
        x, t0, b0 = y, t, b1
    end = np.maximum(price(c["kind"], np.exp(x), c["strike"], c["T"] - days[-1], v) - half, 0)
    return float(1 - still.mean()), float((still * end).sum() / still.sum()) if still.sum() else float("nan")


def years(now, ends):
    """Years from now to each of these session closes, for option prices. A market day counts 1, a day without a session OFF, and the
    rest of today its share of 24 hours. A year is 252 of the first and 113 of the second (desk/results/odds_clock.md)."""
    today, last = now.astimezone(ET).date(), max(ends).astimezone(ET).date()
    open_days = [d.date() for d in mcal.get_calendar("NYSE").schedule(start_date=today, end_date=last).index]
    rest = max((datetime.combine(today, datetime.min.time(), tzinfo=ET) + timedelta(hours=16) - now).total_seconds(), 0) / 86400
    out = []
    for t in ends:
        d = t.astimezone(ET).date()
        n = sum(today < x <= d for x in open_days)
        out.append((rest * (1 if today in open_days else OFF) + n + OFF * ((d - today).days - n)) / (252 + 113 * OFF))
    return out


def judge(c, bars, now):
    c = dict(c)
    if not c.get("earnings"):
        raise ValueError("next earnings date not given")
    today, last = now.astimezone(ET).date(), datetime.fromisoformat(c["sell_by"]).date()
    known = [] if c["earnings"] == "none" else [datetime.fromisoformat(d).date() for d in c.get("reports") or []]
    ahead = [d for d in known if d >= today] + ([] if c["earnings"] == "none" else [datetime.fromisoformat(c["earnings"]).date()])
    if ahead and min(ahead) <= last:
        raise ValueError(f"earnings on {min(ahead)} come before the last sale day")
    if c["earnings"] != "none" and (len([d for d in known if d < today]) < 2 or min(today - d for d in known if d < today) > timedelta(days=200)):
        raise ValueError("past report dates not saved: pull get_earnings_results, then run tools/archive_pulls.py")
    past = mcal.get_calendar("NYSE").schedule(start_date=today - timedelta(days=12), end_date=today)["market_close"]
    done = max(t.to_pydatetime() for t in past if t.to_pydatetime() <= now).astimezone(ET).date()
    bars = bars[bars.index <= pd.Timestamp(done)]             # finished sessions only
    if bars.empty or bars.index[-1].date() != done:
        raise ValueError(f"prices end before the last session, {done}: pull them again")
    sched = mcal.get_calendar("NYSE").schedule(start_date=today, end_date=c["sell_by"])
    ends = [t.to_pydatetime() for t in sched["market_close"] if t.to_pydatetime().astimezone(ET).date() > today]
    same_day = last == today
    if same_day:
        ends = [t.to_pydatetime() for t in sched["market_close"] if t.to_pydatetime() > now]
    if not ends:
        raise ValueError(f"no session after today up to {c['sell_by']}")
    *days, c["T"] = years(now, ends + [datetime.fromisoformat(c["expiry"] + "T16:00:00").replace(tzinfo=ET)])
    c["size"] = [QUIET if (d.month, d.day) >= (12, 24) else 1.0 for d in (t.astimezone(ET) for t in ends)]
    if same_day:
        t = now.astimezone(ET)
        c["size"][0] *= float(np.interp(t.hour + t.minute / 60, *zip(*REST)))
    if c["T"] <= days[-1] - 1e-9:
        raise ValueError("the last sale day is after expiry")
    ex, amount = c.get("dividend") or (None, 0)
    c["paid"] = amount if ex and today < datetime.fromisoformat(ex).date() <= datetime.fromisoformat(c["expiry"]).date() else 0
    c["iv"] = implied_vol((c["bid"] + c["ask"]) / 2, c["spot"] - c["paid"], c["strike"], c["T"], RATE, c["kind"])
    if not c["iv"] or not math.isfinite(c["iv"]):
        raise ValueError("no implied volatility fits this quote")
    c["sale"] = c.get("sell_at") or math.ceil(c["ask"] * 150 - 1e-9) / 100     # sell_at: the working order of an open trade
    c["cost"], c["sessions"], c["same_day"] = round(100 * c["ask"] + FEE, 2), len(days), same_day
    c["reported"] = report_days(bars, [pd.Timestamp(d) for d in known]) if known else np.zeros(len(bars), bool)
    c["moves"] = np.where(c["reported"], np.nan, np.log(bars["close"]).diff().values)
    if len(bars) < 61:
        raise ValueError("under 61 sessions of prices")
    c["rv20"], c["rv60"] = (float(usual_vol(c["moves"], k)[-1] * math.sqrt(252)) for k in (20, 60))
    c["month"] = float(c["spot"] / bars["close"].iloc[-21] - 1)
    c["last_bar"], c["first_bar"] = str(bars.index[-1].date()), str(bars.index[0].date())
    ways = {f"{'all' if y is None else '3y'}{'' if d else ' no drift'}": (y, d) for y in (None, 3) for d in (True, False)}
    c["days"] = days
    c["odds"] = {k: (windows(c, bars, days, y, d, False), windows(c, bars, days, y, d, True)) for k, (y, d) in ways.items()}
    c["now"] = {k: windows(c, bars, days, y, d, False, True) for k, (y, d) in ways.items()}
    ok = [v[0] for v in c["odds"].values()] + list(c["now"].values())
    c["worst"] = min(ok, key=lambda v: v[1]) if all(ok) else None
    c["verdict"] = "TAKE" if c["worst"] and c["worst"][1] > 0 and min(c["rv20"], c["rv60"]) >= c["iv"] else "SKIP"
    return c


def bet_size(c):
    """Percent of an account the Kelly formula of the GitHub skill position-sizer puts on this at most, halved as it recommends, from
    the worst of the eight averages. 0 when that average is not above zero. The real limit is the risk gate."""
    hit, _, loss, _ = c["worst"]
    win = 100 * (c["sale"] - c["ask"]) - 2 * FEE
    if hit <= 0 or win <= 0:
        return 0.0
    if hit >= 1 or loss >= 0:                                 # never lost in the past: the formula has no answer, and it is not a sure thing
        return None
    return calculate_kelly(SizingParameters(account_size=100, win_rate=hit, avg_win=win, avg_loss=-loss))["half_kelly_pct"]


def text(c):
    L = [f"{c['symbol']} {c['strike']:g} {c['kind']} exp {c['expiry']}, {c['bid']:.2f}/{c['ask']:.2f}, stock {c['spot']:g}: {c['verdict']}",
         f"  cost ${c['cost']:.2f}, sale at {c['sale']:.2f} (+${100 * (c['sale'] - c['ask']) - 2 * FEE:.0f}), {c['sessions']} sessions to {c['sell_by']}{' (sold the same day)' if c['same_day'] else ''}, "
         f"implied {100 * c['iv']:.0f}%, usual moves {100 * c['rv20']:.0f}% (20) {100 * c['rv60']:.0f}% (60), one month {100 * c['month']:+.0f}%, bars {c['first_bar']} to {c['last_bar']}"
         + (f", ${c['paid']:.2f} dividend on {c['dividend'][0]} taken out" if c["paid"] else "" if "dividend" in c else ", dividend not checked: pull get_equity_fundamentals")]
    for k, (a, b) in c["odds"].items():
        if a is None:
            L.append(f"  {k}: not enough history")
            continue
        win = 100 * (c["sale"] - c["ask"]) - 2 * FEE
        L.append(f"  {k}: {100 * a[0]:.0f}% hit (needs {100 * a[2] / (a[2] - win):.0f}%), average ${a[1]:+.2f}, {a[3]} windows, about {a[3] // c['sessions']} separate | closes {100 * b[0]:.0f}%, ${b[1]:+.2f}")
    L.append("  at today's volatility: " + ", ".join(f"{k} {100 * v[0]:.0f}% ${v[1]:+.2f}" if v else f"{k} not enough history" for k, v in c["now"].items()))
    if c["worst"]:
        L.append(f"  tell the user: hits the sale price about {100 * c['worst'][0]:.0f}% of the time, average ${c['worst'][1]:+.2f} a trade")
        k = bet_size(c)
        L.append("  bet size by the standard formula (half Kelly): " + ("not found" if k is None else f"{k:.0f}% of the account" if k >= 0.5 else "0% of the account, the odds do not pay for the risk"))
    if c["verdict"] == "TAKE":
        L.append("  not an edge: options that looked this cheap paid no better than others in the past, so expect less than that average (desk/results/closest_kinds.md, test 5)")
    return "\n".join(L)


LOG = ["date", "time_et", "symbol", "kind", "strike", "expiry", "contract_id", "stock", "bid", "ask", "cost", "sale", "sell_by", "implied_pct",
       "hit_all", "avg_all", "hit_all_nodrift", "avg_all_nodrift", "hit_3y", "avg_3y", "hit_3y_nodrift", "avg_3y_nodrift",
       "worst_hit", "worst_avg", "verdict", "told_user", "real_trade", "result_usd", "result_date", "result_note"]


def log_row(c, now, said=None):
    t = now.astimezone(ET)
    nums = [x for a, _ in c["odds"].values() for x in ((f"{100 * a[0]:.0f}", f"{a[1]:.2f}") if a else ("", ""))]
    worst = (f"{100 * c['worst'][0]:.0f}", f"{c['worst'][1]:.2f}") if c["worst"] else ("", "")
    return [str(t.date()), f"{t:%H:%M}", c["symbol"], c["kind"], f"{c['strike']:g}", c["expiry"], c.get("id", ""), c["spot"], c["bid"], c["ask"], c["cost"],
            c["sale"], c["sell_by"], f"{100 * c['iv']:.0f}", *nums, *worst, c["verdict"], said or c["verdict"], "no", "", "", ""]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--cands")
    src.add_argument("--saved", action="store_true", help="judge the option quotes saved in the last 20 minutes")
    ap.add_argument("--closing", action="store_true", help="market shut: judge the closing quotes, as a plan only")
    ap.add_argument("--bars", nargs="+")
    ap.add_argument("--now")
    ap.add_argument("--log")
    ap.add_argument("--pick", type=int, default=1)
    ap.add_argument("--said", choices=["SKIP"], help="the user is told SKIP although the tool says TAKE")
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now.replace("Z", "+00:00")) if a.now else datetime.now(timezone.utc)
    bars, done, reports, pays, close = load_bars(a.bars) if a.bars else saved_bars(now), [], load_reports(), load_dividends(), None
    if a.closing:
        is_open, close = last_close(now)
        if is_open or a.log or not a.saved:
            ap.error("--closing goes with --saved, never with --log, and only while the market is shut")
        print(f"Closing prices of {close.astimezone(ET):%a %m/%d}. A plan for the next open, not an order: every price will be different.")
    cands, left = saved_cands(now, close=close) if a.saved else (json.load(open(a.cands)), [])
    if left:
        print("left out: " + ", ".join(left))
    if not cands:
        print(f"nothing to judge: no option quote saved {'today from the last close' if close else 'in the last 20 minutes'} passes. Pull quotes, then run tools/archive_pulls.py")
    for c in cands:
        if c.get("earnings") != "none":
            c["reports"] = c.get("reports") or reports.get(c.get("symbol"), [])
            c["earnings"] = c.get("earnings") or next((d for d in c["reports"] if d >= str(now.astimezone(ET).date())), None)
        if "dividend" not in c and c.get("symbol") in pays:
            c["dividend"] = pays[c["symbol"]]
        try:
            done.append(judge(c, bars[c["symbol"]], close or now))
        except (KeyError, ValueError) as e:
            print(f"{c.get('symbol')}: not judged ({type(e).__name__}: {e})")
    done.sort(key=lambda c: c["worst"][1] if c["worst"] else -1e9, reverse=True)
    for k, c in enumerate(done, 1):
        print(f"{k}. {text(c)}")
    if a.log and done:
        row, old = log_row(done[a.pick - 1], now, a.said), []
        if os.path.exists(a.log):
            with open(a.log, newline="") as f:
                old = list(csv.reader(f))
        if any(r[0] == row[0] and r[2:6] == row[2:6] for r in old[1:]):
            print(f"{row[2]} is already in {a.log} today, not logged again")
            return 0
        with open(a.log, "a", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(([] if old else [LOG]) + [row])
    return 0


if __name__ == "__main__":
    sys.exit(main())
