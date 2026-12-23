"""Odds for one bought call or put with a +50% sale, from the stock's own past moves. No broker calls.

    python3 tools/idea_odds.py --cands cands.json --bars pull1.json [pull2.json ...] [--now TIME] [--log desk/ideas.csv --pick 1]

cands.json: [{"symbol": "NU", "kind": "call", "strike": 13.5, "expiry": "2027-01-15", "sell_by": "2027-01-12",
              "spot": 13.255, "bid": 0.35, "ask": 0.38, "earnings": "2027-02-24", "id": "contract id"}]
earnings is the next report date, or "none" for a fund. A report on or before the last sale day is refused, because
implied volatility drops after a report and this tool holds it still.
bars: saved get_equity_historicals output (daily, adjustment_type split, five years when the stock has them).

Buys at the ask, sells at the bid, $0.04 fees each way, implied volatility held where it is now. For every past
window with the same number of sessions: would the stock's best daily price have lifted the bid to +50%? If not, sell
at the last close. The rest of today is not counted, which is on the strict side. Four versions: all years and the last three, each with and without the stock's own drift.
"closes" repeats that on closing prices only, the harsh case.
TAKE needs all four averages above $0, and the stock's last 20 and 60 sessions at least as wild as the option price
implies. Anything else is SKIP. TAKE is not a proven edge. On 234 past IWM and SPY options it came up once and lost, the
ranking showed no skill, and the forecasts ran gloomy, puts most of all (desk/results/idea_odds_check.md).
--log writes the picked idea (1 is the top one) to the log, which later shows whether these ideas make money.
Not modeled: dividends, changing implied volatility, holidays inside past windows, and the luck in picking the best
of several ideas, which flatters whatever comes out on top.
"""
import argparse, csv, json, math, os, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pandas_market_calendars as mcal
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from quant.formulas import implied_vol  # noqa: E402

ET, RATE, FEE = ZoneInfo("America/New_York"), 0.037, 0.04


def price(kind, S, K, T, v):
    T = max(T, 1e-6)
    q = v * math.sqrt(T)
    d1 = (np.log(np.asarray(S, float) / K) + (RATE + v * v / 2) * T) / q
    if kind == "call":
        return S * norm.cdf(d1) - K * math.exp(-RATE * T) * norm.cdf(d1 - q)
    return K * math.exp(-RATE * T) * norm.cdf(q - d1) - S * norm.cdf(-d1)


def load_bars(paths):
    out = {}
    for p in paths:
        t = open(p).read()
        d = json.JSONDecoder().raw_decode(t[t.index('{"data"'):])[0]["data"]["results"]
        for r in d:
            b = [x for x in r["bars"] if not x.get("interpolated")]
            f = pd.DataFrame({k: [float(x[k + "_price"]) for x in b] for k in ("high", "low", "close")},
                             index=pd.to_datetime([x["begins_at"][:10] for x in b]))
            f = pd.concat([out[r["symbol"]], f]) if r["symbol"] in out else f
            out[r["symbol"]] = f[~f.index.duplicated(keep="last")].sort_index()
    return out


def windows(c, bars, days, years, drift, closes):
    """(share that hit the sale price, average dollars, average of the misses, number of windows)."""
    call, n = c["kind"] == "call", len(days)
    f = bars if years is None else bars[bars.index >= bars.index[-1] - pd.DateOffset(years=years)]
    cl, ext = f["close"].values, f["close" if closes else ("high" if call else "low")].values
    adj = 0.0 if drift else math.log(cl[-1] / cl[0]) / (len(cl) - 1)
    st = np.arange(0, len(cl) - n)
    if len(st) < 100:
        return None
    hit, half = np.zeros(len(st), bool), (c["ask"] - c["bid"]) / 2
    for j, day in enumerate(days, 1):
        S = c["spot"] * ext[st + j] / cl[st] * math.exp(-adj * j)
        hit |= price(c["kind"], S, c["strike"], c["T"] - day, c["iv"]) - half >= c["sale"] - 1e-9
    S = c["spot"] * cl[st + n] / cl[st] * math.exp(-adj * n)
    last = np.floor(np.maximum(price(c["kind"], S, c["strike"], c["T"] - days[-1], c["iv"]) - half, 0) * 100 + 1e-9) / 100
    res = np.where(hit, 100 * (c["sale"] - c["ask"]) - 2 * FEE, 100 * (last - c["ask"]) - FEE - FEE * (last > 0))
    return hit.mean(), res.mean(), res[~hit].mean() if (~hit).any() else float("nan"), len(st)


def judge(c, bars, now):
    c = dict(c)
    if not c.get("earnings"):
        raise ValueError("next earnings date not given")
    if c["earnings"] != "none" and datetime.fromisoformat(c["earnings"]).date() <= datetime.fromisoformat(c["sell_by"]).date():
        raise ValueError(f"earnings on {c['earnings']} come before the last sale day")
    sched = mcal.get_calendar("NYSE").schedule(start_date=now.astimezone(ET).date(), end_date=c["sell_by"])
    today = now.astimezone(ET).date()
    ends = [t.to_pydatetime() for t in sched["market_close"] if t.to_pydatetime().astimezone(ET).date() > today]
    if not ends:
        raise ValueError(f"no session after today up to {c['sell_by']}")
    year = 365 * 86400
    days = [(t - now).total_seconds() / year for t in ends]
    c["T"] = (datetime.fromisoformat(c["expiry"] + "T16:00:00").replace(tzinfo=ET) - now).total_seconds() / year
    if c["T"] <= days[-1] - 1e-9:
        raise ValueError("the last sale day is after expiry")
    c["iv"] = implied_vol((c["bid"] + c["ask"]) / 2, c["spot"], c["strike"], c["T"], RATE, c["kind"])
    if not c["iv"] or not math.isfinite(c["iv"]):
        raise ValueError("no implied volatility fits this quote")
    c["sale"] = math.ceil(c["ask"] * 150 - 1e-9) / 100
    c["cost"], c["sessions"] = round(100 * c["ask"] + FEE, 2), len(days)
    r = np.log(bars["close"]).diff()
    c["rv20"], c["rv60"] = (float(r.tail(k).std() * math.sqrt(252)) for k in (20, 60))
    c["month"] = float(c["spot"] / bars["close"].iloc[-21] - 1)
    c["last_bar"], c["first_bar"] = str(bars.index[-1].date()), str(bars.index[0].date())
    c["odds"] = {f"{'all' if y is None else '3y'}{'' if d else ' no drift'}": (windows(c, bars, days, y, d, False), windows(c, bars, days, y, d, True))
                 for y in (None, 3) for d in (True, False)}
    ok = [v[0] for v in c["odds"].values()]
    c["verdict"] = "TAKE" if all(v is not None and v[1] > 0 for v in ok) and min(c["rv20"], c["rv60"]) >= c["iv"] else "SKIP"
    return c


def text(c):
    L = [f"{c['symbol']} {c['strike']:g} {c['kind']} exp {c['expiry']}, {c['bid']:.2f}/{c['ask']:.2f}, stock {c['spot']:g}: {c['verdict']}",
         f"  cost ${c['cost']:.2f}, sale at {c['sale']:.2f} (+${100 * (c['sale'] - c['ask']) - 2 * FEE:.0f}), {c['sessions']} sessions to {c['sell_by']}, "
         f"implied {100 * c['iv']:.0f}%, realized {100 * c['rv20']:.0f}% (20) {100 * c['rv60']:.0f}% (60), one month {100 * c['month']:+.0f}%, bars {c['first_bar']} to {c['last_bar']}"]
    for k, (a, b) in c["odds"].items():
        if a is None:
            L.append(f"  {k}: not enough history")
            continue
        win = 100 * (c["sale"] - c["ask"]) - 2 * FEE
        L.append(f"  {k}: {100 * a[0]:.0f}% hit (needs {100 * a[2] / (a[2] - win):.0f}%), average ${a[1]:+.2f}, {a[3]} windows, about {a[3] // c['sessions']} separate | closes {100 * b[0]:.0f}%, ${b[1]:+.2f}")
    return "\n".join(L)


LOG = ["date", "time_et", "symbol", "kind", "strike", "expiry", "contract_id", "stock", "bid", "ask", "cost", "sale", "sell_by", "implied_pct",
       "hit_all", "avg_all", "hit_all_nodrift", "avg_all_nodrift", "hit_3y", "avg_3y", "hit_3y_nodrift", "avg_3y_nodrift",
       "verdict", "real_trade", "result_usd", "result_date", "result_note"]


def log_row(c, now):
    t = now.astimezone(ET)
    nums = [x for a, _ in c["odds"].values() for x in ((f"{100 * a[0]:.0f}", f"{a[1]:.2f}") if a else ("", ""))]
    return [t.date(), f"{t:%H:%M}", c["symbol"], c["kind"], f"{c['strike']:g}", c["expiry"], c.get("id", ""), c["spot"], c["bid"], c["ask"], c["cost"],
            c["sale"], c["sell_by"], f"{100 * c['iv']:.0f}", *nums, c["verdict"], "no", "", "", ""]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cands", required=True)
    ap.add_argument("--bars", required=True, nargs="+")
    ap.add_argument("--now")
    ap.add_argument("--log")
    ap.add_argument("--pick", type=int, default=1)
    a = ap.parse_args(argv)
    now = datetime.fromisoformat(a.now.replace("Z", "+00:00")) if a.now else datetime.now(timezone.utc)
    bars, done = load_bars(a.bars), []
    for c in json.load(open(a.cands)):
        try:
            done.append(judge(c, bars[c["symbol"]], now))
        except (KeyError, ValueError) as e:
            print(f"{c.get('symbol')}: not judged ({type(e).__name__}: {e})")
    done.sort(key=lambda c: min((v[0][1] if v[0] else -1e9) for v in c["odds"].values()), reverse=True)
    for k, c in enumerate(done, 1):
        print(f"{k}. {text(c)}")
    if a.log and done:
        new = not os.path.exists(a.log)
        with open(a.log, "a", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            if new:
                w.writerow(LOG)
            w.writerow(log_row(done[a.pick - 1], now))
    return 0


if __name__ == "__main__":
    sys.exit(main())
