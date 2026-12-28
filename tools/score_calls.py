"""Every direction call given to the user (this stock goes up, goes down), and how it turned out. Reads and writes desk/calls.csv only.

    python3 tools/score_calls.py                                      the calls, what is due, and the count
    python3 tools/score_calls.py --add NVDA up 142.65 141.83 "last close" 2026-12-28 open "chip bill news"
                                 ticker, up or down, price when said, the price it is judged against, what that is, day, when, why
    python3 tools/score_calls.py --exit NVDA 2026-12-28 141.20         judge the call that was due that day, at a price you pulled

Right, wrong or flat is decided by the GitHub skill signal-postmortem: under 0.5% either way is flat, more than 2% the wrong way is badly
wrong. A call is written down when it is given, never afterwards, so the count cannot be prettied up.
"""
import argparse, csv, os, sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pandas_market_calendars as mcal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skills", "signal-postmortem", "scripts"))
from postmortem_recorder import calculate_return, classify_outcome  # noqa: E402

CALLS, ET = os.path.join(ROOT, "desk", "calls.csv"), ZoneInfo("America/New_York")
COLS = ["said_date", "said_et", "ticker", "call", "price_then", "against", "against_what", "judge_date", "judge_at", "why", "result_price", "move_pct", "result"]
WORDS = {"TRUE_POSITIVE": "right", "FALSE_POSITIVE": "wrong", "FALSE_POSITIVE_SEVERE": "badly wrong", "NEUTRAL": "flat"}


def judge(call, against, price):
    """(move in percent, right, wrong, badly wrong or flat)."""
    move = calculate_return(float(against), float(price))
    return round(100 * move, 2), WORDS[classify_outcome({"up": "LONG", "down": "SHORT"}[call], move, "UNKNOWN", "UNKNOWN")]


def moment(day, when):
    """The open or the close of that day as a time, or None when the market is closed that day or it is neither."""
    s = mcal.get_calendar("NYSE").schedule(start_date=day, end_date=day)
    return s[f"market_{when}"].iloc[0].to_pydatetime() if len(s) and when in ("open", "close") else None


def read(path=CALLS):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write(rows, path=CALLS):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def summary(rows, today):
    out = [f"{r['said_date']} {r['said_et']} ET  {r['ticker']} {r['call']} from {r['against']} ({r['against_what']}), judged at the {r['judge_date']} {r['judge_at']}: " +
           (f"{r['result']}, {float(r['move_pct']):+.2f}% to {r['result_price']}" if r["result"] else "DUE" if r["judge_date"] <= today else "waiting") for r in rows]
    done = [r["result"] for r in rows if r["result"]]
    n = {k: done.count(k) for k in ("right", "wrong", "badly wrong", "flat")}
    out.append(f"Count: {n['right']} right, {n['wrong'] + n['badly wrong']} wrong ({n['badly wrong']} badly), {n['flat']} flat, {len(rows) - len(done)} open." +
               ("" if n["right"] + n["wrong"] + n["badly wrong"] >= 20 else " Too few to say anything, a coin gets half."))
    return "\n".join(out)


def main(argv=None, path=CALLS, now=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--add", nargs=8, metavar=("TICKER", "UP_OR_DOWN", "PRICE_THEN", "AGAINST", "WHAT", "DAY", "WHEN", "WHY"))
    ap.add_argument("--exit", nargs=3, metavar=("TICKER", "DAY", "PRICE"))
    a = ap.parse_args(argv)
    now, rows = (now or datetime.now(timezone.utc)).astimezone(ET), read(path)
    if a.add:
        t, call, then, against, what, day, when, why = a.add
        try:
            day = str(datetime.strptime(day, "%Y-%m-%d").date())
        except ValueError:
            ap.error("write the day like 2026-12-28")
        due = moment(day, when)
        if call not in ("up", "down") or float(then) <= 0 or float(against) <= 0 or not due or due <= now:
            ap.error("the call is up or down, prices are above zero, and it is judged at the open or the close of a market day, still to come")
        rows.append(dict(zip(COLS, [str(now.date()), f"{now:%H:%M}", t.upper(), call, then, against, what, day, when, why, "", "", ""])))
        write(rows, path)
    if a.exit:
        t, day, price = a.exit
        open_ = [r for r in rows if r["ticker"] == t.upper() and r["judge_date"] == day and not r["result"]]
        if float(price) <= 0 or any(moment(day, r["judge_at"]) > now for r in open_):
            print("The price must be above zero and that open or close must have come, nothing written.", file=sys.stderr)
            return 2
        if len(open_) != 1:
            print(f"{len(open_)} open calls on {t.upper()} for {day}, nothing written.", file=sys.stderr)
            return 2
        open_[0]["result_price"] = price
        open_[0]["move_pct"], open_[0]["result"] = judge(open_[0]["call"], open_[0]["against"], price)
        write(rows, path)
    print(summary(rows, str(now.date())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
