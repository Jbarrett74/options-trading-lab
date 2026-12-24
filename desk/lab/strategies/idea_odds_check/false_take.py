"""When does tools/idea_odds.py say TAKE on made-up stocks? About a minute for 200 each. Result: desk/results/idea_odds_check.md
Five years of random daily prices per stock with no drift, one 13.5 call or 13 put on a $13.255 stock (the 2026-12-23 NU
quote, 0.35/0.38, implied volatility about 34%). Some stocks also jump on their quarterly report, or jumped once, ten
sessions ago. "old" is the first version of the rule, "new" is the tool's own answer."""
import math, os, sys
from datetime import datetime, timezone
from multiprocessing import Pool

import numpy as np
import pandas as pd
from pandas_market_calendars.calendar_registry import get_calendar

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), ROOT]
import idea_odds as I  # noqa: E402

NOW, N, STEPS, SPOT = datetime(2026, 12, 23, 16, 44, tzinfo=timezone.utc), 1264, 26, 13.255
FULL = get_calendar("NYSE").schedule(start_date="2026-12-01", end_date="2027-01-31")


class Cal:                                     # the same calendar, without looking it up a thousand times
    @staticmethod
    def get_calendar(_):
        return Cal()

    def schedule(self, start_date, end_date):
        return FULL[(FULL.index >= pd.Timestamp(start_date)) & (FULL.index <= pd.Timestamp(end_date))]


I.mcal = Cal
I.QUIET = 1.0                                  # these stocks have no quiet Christmas week
CALL = dict(symbol="X", kind="call", strike=13.5, expiry="2027-01-15", sell_by="2027-01-12", spot=SPOT, bid=0.35, ask=0.38, earnings="none")
T = (datetime(2027, 1, 15, 16, tzinfo=I.ET) - NOW).total_seconds() / (365 * 86400)
IV = float(I.implied_vol(0.365, SPOT, 13.5, T, I.RATE, "call"))
MID = float(I.price("put", SPOT, 13.0, T, IV))
PUT = dict(CALL, kind="put", strike=13.0, bid=round(MID - 0.015, 2), ask=round(MID + 0.015, 2))


DAYS = pd.bdate_range(end="2026-12-22", periods=N)
LAST = N - 28                                  # the last report came out 28 sessions ago, the others every 65


def path(old, mid, new, k):
    """Years one and two at old, then mid, then the last k sessions at new."""
    return np.concatenate([np.full(N - 756, old), np.full(756 - k, mid), np.full(k, new)])


EVEN = np.full(N, IV)
CASES = {"fair price, steady stock, call": (EVEN, CALL),
         "fair price, 8% jumps on reports, call": (EVEN, CALL, "reports", .08),
         "fair price, 15% jumps on reports, call": (EVEN, CALL, "reports", .15),
         "fair price, 15% jumps on reports, put": (EVEN, PUT, "reports", .15),
         "fair price, one 25% jump ten sessions ago, call": (EVEN, CALL, "once", .25),
         "fair price, one 25% jump ten sessions ago, put": (EVEN, PUT, "once", .25),
         "fair price, 55% for years, calm for 60 sessions, call": (path(.55, .55, IV, 60), CALL),
         "fair price, 65% then 45%, calm for 60 sessions, call": (path(.65, .45, IV, 60), CALL),
         "fair price, 55% for years, calm for 60 sessions, put": (path(.55, .55, IV, 60), PUT),
         "fair price, 55% for years, calm for 250 sessions, call": (path(.55, .55, IV, 250), CALL),
         "fair price, 25% for years, wild for 60 sessions, call": (path(.25, .25, IV, 60), CALL),
         **{f"too cheap, stock really moves at {int(100 * v)}%, call": (np.full(N, v), CALL) for v in (.40, .45, .50, .60)}}


def history(vols, rng, what=None, size=0):
    """Prices, and the report dates Robinhood would list (the next one and the last seven)."""
    z = rng.standard_normal((N, STEPS)) * (vols / math.sqrt(252 * STEPS))[:, None] - (vols ** 2 / (2 * 252 * STEPS))[:, None]
    dates = []
    if what == "reports":
        at = [k + int(rng.integers(-3, 4)) for k in range(LAST, 5, -65)]          # after the close, so the next session jumps
        z[np.array(at) + 1, 0] += rng.standard_normal(len(at)) * size
        dates = [str(DAYS[k].date()) for k in at[:7]][::-1] + ["2027-02-11"]
    elif what == "once":
        z[N - 10, 0] += size * rng.choice([-1, 1])
    x = np.cumsum(z).reshape(N, STEPS)
    x -= x[-1, -1]
    full = np.column_stack([np.concatenate([[x[0, 0]], x[:-1, -1]]), x])
    return pd.DataFrame(dict(high=SPOT * np.exp(full.max(1)), low=SPOT * np.exp(full.min(1)), close=SPOT * np.exp(x[:, -1])), index=DAYS), dates


def one(a):
    name, i = a
    vols, c, *jump = CASES[name]
    h, dates = history(vols, np.random.default_rng([i, list(CASES).index(name)]), *jump)
    r = I.judge(dict(c, earnings=dates[-1], reports=dates) if dates else c, h, NOW)
    first, move = I.judge(c, h, NOW), np.log(h["close"]).diff()                # the first version knew nothing about reports
    wild = min(move.tail(k).std() * math.sqrt(252) for k in (20, 60)) >= first["iv"]
    return name, wild and min(v[0][1] for v in first["odds"].values()) > 0, r["verdict"] == "TAKE"


if __name__ == "__main__":
    m = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    with Pool(min(4, os.cpu_count() or 1)) as p:
        out = p.map(one, [(k, i) for k in CASES for i in range(m)], chunksize=8)
    for k in CASES:
        q = [o for o in out if o[0] == k]
        print(f"{k:<56} old TAKE {100 * np.mean([o[1] for o in q]):3.0f}%  new {100 * np.mean([o[2] for o in q]):3.0f}%  ({len(q)} stocks)")
