"""Builds the data files of the dashboard page "Trading desk, live" from what is saved in this repo. No broker calls.

    python3 dashboard/build.py     writes dashboard/data/*.json, each with this script inside so it can be rerun

Files: spy_mornings (every option contract of each saved morning map), spy_bars (SPY 5-minute prices), tests (one row per tested
version of a rule), trades (closed real trades), balance (the 21-year test of the morning balance prices).
"""
import collections, csv, glob, gzip, json, os, re, sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "dashboard", "data")
FROM = "2026-12-11"  # the session before the first saved morning
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "dashboard")]
import test_names  # noqa: E402
import tested  # noqa: E402


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def utc(s):
    s = re.sub(r"\.(\d{6})\d*", r".\1", s.strip().replace("Z", "+00:00"))
    t = datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def iso(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ------------------------------------------------------------------ SPY option maps of the saved mornings
def mornings():
    """Every contract of each morning's SPY snapshot, with delta, theta and vega joined from the same pull in data/archive."""
    maps = [r for r in csv.DictReader(open(os.path.join(ROOT, "desk/lab/gamma/log.csv"), newline="")) if r["ticker"] == "SPY" and r["event"] == "map_am"]
    ids = {}
    with gzip.open(os.path.join(ROOT, "data/archive/option_instruments.csv.gz"), "rt", newline="") as f:
        for r in csv.DictReader(f):
            if r["symbol"] == "SPY":
                ids[r["id"]] = (r["expiration_date"], r["type"], float(r["strike"]))
    quotes = collections.defaultdict(list)
    with gzip.open(os.path.join(ROOT, "data/archive/option_quotes.csv.gz"), "rt", newline="") as f:
        for r in csv.DictReader(f):
            if r["instrument_id"] in ids:
                quotes[ids[r["instrument_id"]]].append((utc(r["updated_at"]), r))
    out = []
    for m in maps:
        snap = list(csv.DictReader(open(os.path.join(ROOT, m["snapshot"]), newline="")))
        asof = max(utc(r["updated_at_utc"]) for r in snap)
        for r in snap:
            at, k = utc(r["updated_at_utc"]), (r["expiry"], r["type"], float(r["strike"]))
            near = [q for q in quotes.get(k, []) if abs((q[0] - at).total_seconds()) < 120]
            q = min(near, key=lambda q: abs((q[0] - at).total_seconds()))[1] if near else {}
            out.append(dict(day=m["date"], asof=iso(asof), spot=float(m["spot"]), expiry=k[0], type=k[1], strike=k[2], bid=num(r["bid"]), ask=num(r["ask"]),
                            iv=num(r["iv"]), delta=num(q.get("delta")), gamma=num(r["gamma"]), theta=num(q.get("theta")), vega=num(q.get("vega")),
                            oi=int(num(r["open_interest"]) or 0), volume=int(num(q.get("volume")) or 0)))
    return out


# ------------------------------------------------------------------ SPY 5-minute prices
def bars():
    """SPY 5-minute bars from 4:00am to the close, from every saved pull, newest pull wins. Filled-in bars are left out."""
    got = {}

    def take(answer):
        for res in ((answer or {}).get("data") or {}).get("results") or []:
            if res.get("symbol") == "SPY" and res.get("interval") == "5minute":
                for b in res["bars"]:
                    if b.get("session") in ("pre", "reg") and not b.get("interpolated") and b["begins_at"] >= FROM:
                        got[b["begins_at"]] = b

    for path in sorted(glob.glob(os.path.join(ROOT, "data/archive/robinhood/*.jsonl.gz"))):
        with gzip.open(path, "rt") as f:
            for line in f:
                if '"get_equity_historicals"' in line and '"5minute"' in line and '"SPY"' in line:
                    a = json.loads(line)["output"]
                    try:
                        take(json.loads(a) if isinstance(a, str) else a)
                    except ValueError:  # a refusal in words, not an answer
                        continue
    out = []
    for t in sorted(got):
        b, at = got[t], utc(t)
        out.append(dict(day=(at - timedelta(hours=5)).strftime("%Y-%m-%d") if not dst(at) else (at - timedelta(hours=4)).strftime("%Y-%m-%d"), t=iso(at), session=b["session"],
                        open=float(b["open_price"]), high=float(b["high_price"]), low=float(b["low_price"]), close=float(b["close_price"]), volume=int(b["volume"])))
    return out


def dst(t):
    y = t.year
    a = datetime(y, 3, 8, 7, tzinfo=timezone.utc)
    b = datetime(y, 11, 1, 6, tzinfo=timezone.utc)
    return a + timedelta(days=(6 - a.weekday()) % 7) <= t < b + timedelta(days=(6 - b.weekday()) % 7)


# ------------------------------------------------------------------ closed real trades
NAMES = dict(RIG="Transocean", KKR="KKR", RGTI="Rigetti", NU="Nu Holdings", SPY="SPY", NVDA="Nvidia", IWM="IWM", CRWV="CoreWeave")


def trades():
    led = list(csv.DictReader(open(os.path.join(ROOT, "paper_trading/real_trades.csv"), newline="")))
    out = []
    for c in (r for r in led if r["action"] == "close"):
        o = next(r for r in led if r["action"] == "open" and r["ticker"] == c["ticker"] and r["structure"] == c["structure"])
        exp = re.search(r"exp (\d{4}-\d\d-\d\d)", c["structure"])[1]
        qty = int(re.search(r"x(\d+)$", c["structure"])[1])
        strikes = re.findall(r"(\d+(?:\.\d+)?)[CP] ", c["legs"])
        spread = "spread" in c["structure"]
        kind = "put" if "put" in c["structure"] else "call"
        out.append(dict(id=f"{c['ticker']}-{c['date']}", ticker=c["ticker"], name=NAMES.get(c["ticker"], c["ticker"]),
                        what=("/".join(strikes) + f" {kind} spread" if spread else f"{strikes[0]} {kind}") + (f", {qty} contracts" if qty > 1 else ""),
                        expiry=exp, opened=o["date"], closed=c["date"], quantity=qty, paid=float(o["price"].split()[0]), sold=float(c["price"].split()[0]), result=float(c["pnl"])))
    out.sort(key=lambda r: r["closed"])
    run = 0
    for r in out:
        run = round(run + r["result"], 2)
        r["running"] = run
    return out


# ------------------------------------------------------------------ every tested version of a rule
KINDS = [  # key, families, name, what was tried, how it ended (sources: the pages in desk/results)
    ("own", ("originals",), "My first own ideas", "SPY, QQQ and IWM spreads after a drop, in expiry week, or when options looked dear.",
     "Two IWM spreads looked good because the model priced IWM options too cheap. At real option prices 32 of those trades made about $5 each with a score of 0.4, no different from zero."),
    ("mood", ("regime",), "Market-mood filters", "SPY spreads bought at 10:15am and sold 5 days later, or sold and settled the same day, only on days a filter liked. The filters are the trend, the fear index, the day of the week and two mood models.",
     "The best scored 1.6, selling same-day put spreads when the fear index is low. The bar is 3.0."),
    ("sameday", ("credit0dte",), "Selling same-day spreads", "The rules of the GitHub bots: sell a SPY spread that ends the same day.",
     "Ten of the 17 versions never found a spread that paid enough. Four that fit the $60 limit traded, and all four lost. The other three can lose more than $60."),
    ("saty", ("saty",), "Saty chart signals", "SPY spreads bought when SPY reaches a Saty level. The golden gate is 0.38 of a normal day's range away from yesterday's close, the triggers are 0.24 away.",
     "Every version priced as an option trade lost money."),
    ("monthly", ("v2designs", "h3", "realprice_retest"), "Spreads around monthly expiry", "Iron flies sold and spreads bought before monthly expiry, call spreads at the turn of the month, and put spreads sold for one night before an expiry.",
     "The best scored 0.8. The bar is 3.0."),
    ("daily", ("batch1216", "batch1217", "batch1218", "batch1221", "batch1222", "batch1223", "batch1224", "k1"), "New SPY ideas, day by day",
     "Fear index jumps, gaps, holidays, bonds, oil, dark-pool buying, look-alike days and more, from 12/16 to 12/24. Spreads run to the first Friday after the days named, single options have a sale waiting at +50%.",
     "None reached the bar."),
    ("news", ("fomc", "cpi", "event_fade"), "Fed and inflation days", "Spreads bought or sold the day before, or the day of, the news, and held to the first Friday after the days named.", "Every version lost money."),
    ("late", ("gamma_late",), "Last half hour and dealer gamma", "Follow the day's move from 3:30pm on days when option dealers have to chase it.", "Two versions held up on 2011 to 2022 prices. Nothing since 2021."),
    ("exit", ("exit_rule",), "When to sell", "Sell at +50%, at double, at triple or never, on 196 real calls and on modeled ones.", "Nothing clearly beat selling at +50%, so that rule stays."),
    ("reports", ("earnings_run", "report_runup", "report_season", "after_report"), "Around company reports", "Buy ahead of a report, or after a good or bad one.",
     "Calls ahead of reports made a little on real prices, mostly because the whole market rose in those weeks."),
    ("insiders", ("insider_buys",), "After insiders buy", "Buy a call on a big stock after its executives or directors bought shares with their own money. 2,666 such buys in 347 stocks, 2013 to 2018.",
     "All three versions fail. The stocks did a little worse than the average stock afterwards. No option was priced, only the stocks' own moves."),
    ("drops", ("drop_call", "drop_market"), "After a market drop", "A cheap SPY or IWM call after a fall of 1% or more at real option prices, and the whole market after such a fall since 1970.",
     "All four call versions lost money from 2022 on. The market itself did not bounce more than usual from 1970 to 2004."),
    ("stocks", ("stock_pick",), "Picking stocks by chart", "Twelve chart rules for which stock to buy a call or a put on.", "The best scored 2.9, a put rule that only lost less than other puts did. No option was priced, only the stocks' own moves."),
    ("cheap", ("cheap_options",), "Options that look cheap", "Buy a call and a put together when a stock's options look cheap against its own swings.", "All five lost money."),
    ("calm", ("calm_stretch",), "After a calm stretch", "Buy a call and a put together once a stock or fund has been calm for 30 days.",
     "All four lost money. The best one lost less than the same trade on ordinary days, because prices moved a little more after the calm, but not enough to pay for the options."),
    ("fear", ("fear_indexes",), "Cboe's other fear indexes", "Buy a SPY call or put when one of five measures of fear is unusual, like the next 9 days against the next 30, or the price of crash insurance.",
     "None holds. One looked great, 79% winners on 73 trades, until I found that my price model made those calls too cheap. Corrected, it just missed. At real option prices from 2018 to 2026 it won 41% of 44 trades, no better than ordinary days, so it is closed."),
    ("weekend", ("weekend",), "Over the weekend", "Does an option lose more of its price from Friday to Monday than on a weeknight? Real prices of 485 SPY, QQQ and IWM options and 240 pairs on large stocks.",
     "Only a little. No clear difference on the index funds, about 2% of the option's price on large stocks, so about $1 on a $50 option. That is far from three days of decay."),
    ("oneday", ("one_day_jump",), "One-day stock trades", "A call or put for one to three days on 155 big names after a gap, a jump, a drop, a new high or low, heavy volume or a run of days.",
     "Two passed only because my plan left out each stock's wildest day of the quarter. The scores below still leave it out. The last column has them with every day in, and nothing holds up."),
    ("bitcoin", ("kalshi15m",), "15-minute Bitcoin on Kalshi", "Bet on Bitcoin up or down for 15 minutes at real Kalshi prices.", "Nothing beat the fees by more than luck on new days."),
    ("balance", ("morning_balance",), "Morning balance prices", "Does SPY come back to the open, yesterday's close or the middle of a range?",
     "Yesterday's close pulls a little, about 0.01% a trade. That is far too small to pay for an option."),
]
OF = {f: k for k in KINDS for f in k[1]}
MODEL = "The model priced IWM options too cheap. At real option prices this rule and its twin made about $5 a trade on 32 trades, with a score of 0.4."
SIGNAL = "It compares IWM's moves with modeled option prices, and the model priced IWM options too cheap in those years."
WILD = "My plan left out each stock's wildest day, and that day is only known afterwards. With every day in it scores {}, then {} on new days."
WHY = {
    ("kalshi15m", "C minute 5 ask 0.95 to 0.99"): "It rests on 53 trades that all won. The next 38 made 0.6 cents a contract with a score of 0.2, no different from zero.",
    ("one_day_jump", "gap up .75 sd fade hold 1"): WILD.format("1.6", "0.7"),
    ("one_day_jump", "gap down .75 sd fade hold 1"): WILD.format("2.6", "0.8"),
    ("one_day_jump", "gap down .75 sd fade hold 3"): "On new days it scored 1.8 and needed 2.0. " + WILD.format("1.3", "-0.1"),
    ("originals", "H5|IWM|bullput|W2|ret<=-1.5|hold"): "In 2023 to 2026 it made $3.67 a trade, and lost $1.02 once costs were half again as high.",
    ("originals", "H1|IWM|bullcall|W2|ret<=-1.0|tp2"): MODEL,
    ("originals", "H1|IWM|bullcall|W2|ret<=-1.5|tp2"): MODEL,
    ("fear_indexes", "F5 VIX9D over VIX in the top tenth of its past year with VIX under VIX3M, call 5 sessions"): "My price model made these calls too cheap. Corrected on 2,107 real option prices it scored 2.95 and needed 3, and 1.83 against ordinary days, where it needed 2.",
    ("morning_balance", "E2 yesterday's close"): "It needed 5 points and got 4.95, then scored 1.5 in 2018 to 2022. The gain is about 0.01% a trade.",
}
for _r in ("0.40", "0.45", "0.48"):
    WHY[("kalshi15m", f"E both sides resting at {_r}")] = "My first run filled these orders at the wrong price and made them look worse than they are. Done right they still lose about 2 cents a contract."
for _r in ("none", "1.15", "1.30", "1.50"):
    WHY[("originals", f"signal|H3|IWM|vix/rv20>={_r}|H4")] = SIGNAL

GATE = dict(hmm5_switch_ok="the mood model sees no stress and is sure of it", hmm5_argmax_calm="the mood model sees no stress", hmmvol_switch_ok="the swings model says calm and is sure of it", vix_low="the fear index is low",
            vix_mid="the fear index is in the middle", vix_high="the fear index is high", vrp_high="options are dear", vrp_low="options are cheap", above_sma20="price is above its 20-day average",
            above_sma50="price is above its 50-day average", above_sma200="price is above its 200-day average", trend_all_up="every trend points up", trend_all_down="every trend points down",
            prior_big_move="the day before moved a lot", prior_small_move="the day before moved little", prior_down="the day before was down", dow_mon="it is Monday", dow_tue="it is Tuesday",
            dow_wed="it is Wednesday", dow_thu="it is Thursday", dow_fri="it is Friday", month_end_week="it is the last week of the month", opex_week="it is expiry week")
SIDE = dict(put_debit="Buy a SPY put spread for 5 days", call_debit="Buy a SPY call spread for 5 days", put_credit0="Sell a same-day SPY put spread")
SATY = dict(GGbull_all="golden gate up", GGbear_all="golden gate down", S1_bilbo_bull="golden gate up with strong hourly momentum", S2_bilbo_bear="golden gate down with weak hourly momentum",
            S12_before_noon="golden gate up or down with hourly momentum, before noon", S3_call_trigger="call trigger", S3b_put_trigger_ref="put trigger", S4_compression="end of a squeeze on the 10-minute chart")
HOW = dict(hold="held to expiry", tp2="sold at double", limitmid_nochase="limit order at the middle price or no trade", limitmid_chase="limit order at the middle price, paid up after 30 minutes")
HOW["gate:none"] = "every week"
HOW.update({f"gate:{x}": f"when the fear index is {x} times recent swings or more" for x in ("1.15", "1.3", "1.5")})
DAYS = lambda n: f"{n} day" + ("" if str(n) == "1" else "s")  # noqa: E731


def drop(code):
    m = re.match(r"ret<=-([\d.]+)(\+sma200)?$", code)
    if m:
        return f"after a drop of {float(m[1]):g}% or more" + (" in an uptrend" if m[2] else "")
    return {"all days": "on any day", "vixspike1.2": "after a jump in the fear index", "vixspike1.2+sma200": "after a jump in the fear index in an uptrend",
            "opex week": "in expiry week", "opex": "in expiry week", "other weeks": "outside expiry week"}.get(code, code)


def rule(r):
    """The version in plain words: the names in test_names.py first, then the logged pattern."""
    f, v = r["family"], r["variant"]
    name = test_names.plain_name(f, v)
    if name:
        return name
    if f == "originals" and "|" in v:
        p = v.split("|")
        if p[0] == "signal" and p[1] == "H3":
            k = re.search(r">=([\d.]+|none)", v)[1]
            return f"{p[2]}'s 4-day move against what options priced in" + ("" if k == "none" else f", fear index {float(k):g} times recent swings or more")
        if p[0] == "signal":
            return f"{p[2]} itself {drop(p[3])}" + ("" if p[4] == "H0" else f", held {DAYS(p[4][1:])}")
        side = dict(bullcall="call spread bought", bearput="put spread bought", bullput="put spread sold", bearcall="call spread sold", ironfly="iron fly sold", fly="iron fly sold", ifly="iron fly sold").get(p[2], p[2])
        rest = [HOW.get(x) or drop(x) for x in p[4:]]
        wide = "sides as far out as the limit allows" if p[3] == "W0" else f"${p[3][1:]} wide"
        return f"{p[1]} {side}, {wide}, " + ", ".join(rest)
    if f == "regime":
        m = re.match(r"(\w+) \| gate (\w+) (ON|OFF)", v)
        if m and m[1] in SIDE:
            return f"{SIDE[m[1]]} when {GATE.get(m[2], m[2])}" + ("" if m[3] == "ON" else ", reversed")
    if f == "saty":
        p = v.replace("signal:", "").split("|")
        return f"Saty {SATY[p[0]]}, " + ("SPY itself" if v.startswith("signal:") else f"${p[1][1:]} wide spread" + (", strikes moved to fit the limit" if "fit" in p else "") + "".join(f", options {round(100 * float(x[2:]) - 100)}% jumpier than the model says" for x in p if x.startswith("iv")))
    if f == "kalshi15m":
        m = re.match(r"C minute (\d+) ask 0\.(\d\d) to 0\.(\d\d)", v)
        if m:
            return f"At minute {m[1]}, buy any side priced {int(m[2])} to {int(m[3])} cents"
        m = re.match(r"B minute (\d+) side (ahead|behind)", v)
        if m:
            return f"At minute {m[1]}, buy the side that is {m[2]}"
        return v
    if f == "one_day_jump":
        m = re.match(r"(.+) (follow|fade) hold (\d)$", v)
        if m and m[1] == "narrowest of 7":
            return f"After the narrowest day of the last 7, trade {'with' if m[2] == 'follow' else 'against'} the 20-day trend, {DAYS(m[3])}"
        if m:
            w = m[1].replace("gap up .75 sd", "a gap up").replace("gap down .75 sd", "a gap down").replace("up 2 sd", "a big jump").replace("down 2 sd", "a big drop").replace("2x volume, up", "an up day on double volume").replace("2x volume, down", "a down day on double volume")
            w = {"10 strongest, 5 days": "being one of the 10 strongest stocks of 5 days", "10 weakest, 5 days": "being one of the 10 weakest stocks of 5 days"}.get(w, w)
            w = re.sub(r"^252-day (high|low)", r"a one-year \1", re.sub(r"^(\d\d-day (?:high|low))", r"a \1", w))
            return f"After {w}, " + ("follow it" if m[2] == "follow" else "bet on the turn") + f", {DAYS(m[3])}"
        return v
    return re.sub(r"^[A-Z]\d+ ", "", v)[:1].upper() + re.sub(r"^[A-Z]\d+ ", "", v)[1:]


def money(x, d=2):
    return f"{'-' if x < 0 else '+'}${abs(x):,.{d}f}"


def no_average(r):
    """Rows without a result in dollars: why there is none, or what was measured in its place."""
    f, verdict, notes = r["family"], r["verdict"], r["notes"]
    if f == "credit0dte":
        return "never found a spread that brought in enough"
    if f == "saty":
        return f"{float(re.search(r'mean (-?[0-9.]+[0-9])', notes)[1]):+.3f} of a normal day's range to the close, no option priced"
    m = re.search(r"window (?:beat random by )?([\d.]+) prob points", verdict)
    if m:
        return f"right {m[1]} points {'less' if 'WORSE' in verdict else 'more'} often than on random days, not enough to pay the costs, so no trade was priced"
    if num(r["n"]) == 0:
        return "no same-day options on that weekday in those years" if f == "regime" else "no trade fit the $60 limit"
    return None


def average(r):
    """The average result with its unit. The registries hold several units, each row's notes say which."""
    x, f, v, notes = num(r["mean_pnl"]), r["family"], r["variant"], r["notes"]
    beat = "" if x is None else "beat" if x > 0 else "trailed"
    if x is None:
        return no_average(r)
    if f == "originals" and v.startswith("signal|H3"):
        return f"{x:.2f} of the move priced in, 0.80 is fair"
    if f == "originals" and v.startswith("signal"):
        return f"{x:+.2f}% a trade, the fund itself"
    if f == "report_season":
        return f"{x:+.3f}% a day against all other days, the market itself"
    if f == "drop_market":
        return f"{x:+.2f}% against an average stretch, the market itself"
    if f == "stock_pick":
        own = float(re.search(r" move ([+-][\d.]+)\.", notes)[1])
        return f"{beat} the average stock by {abs(x):.2f} of a normal 15-day move. The move in the trade's own direction was {own:+.2f}"
    if f in ("report_runup", "after_report", "insider_buys"):
        own = re.search(r"([+-][\d.]+)% a report", notes)[1]
        return f"{beat} {'quiet stocks' if f == 'report_runup' else 'the average stock'} by {abs(x):.2f} of a normal day's move, {own}% a {'signal' if f == 'insider_buys' else 'report'}, no option priced"
    if f == "kalshi15m" and v.startswith("I "):
        return f"{round(num(r['win_rate']) * num(r['n']))} of {r['n']} moments left money after fees"
    if f == "kalshi15m":
        return f"{100 * x:+.1f} cents a contract"
    if f == "one_day_jump":
        return f"{x:+.1f}% of the price paid, averaged by day"
    if f == "morning_balance":
        return f"went back on {100 * num(r['win_rate']):.1f}% of days, {abs(x):.1f} points {'more' if x > 0 else 'less'} often than it went as far the other way"
    if f in ("cheap_options", "calm_stretch"):
        return f"{money(x)} per $55 in a call and a put"
    if f == "weekend":
        return f"lost {abs(x):.1f}% of its price {'more' if x < 0 else 'less'} than on a weeknight"
    if f in ("exit_rule", "batch1223", "batch1224", "earnings_run", "drop_call", "fear_indexes"):
        return f"{money(x)} per $55 option"
    return f"{money(x)} a trade"


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
PERIOD = {"design": "2005 to 2017", "validation": "2018 to 2022", "holdout": "2023 to 2026", "design+validation": "2005 to 2022, first years included", "reports of 2025": "reports of 2025", "2005-2017, every session": "2005 to 2017",
          "monthly expiries 2018-01 to 2026-11": "Jan 2018 to Nov 2026", "2020-04 to 2023-05 sample": "a sample from Apr 2020 to May 2023", "2026-12-25 23:42 to 2026-12-26 00:57 ET": "the night of Dec 25, 2026"}


def years(p):
    """design 2010-06 to 2017 becomes Jun 2010 to 2017."""
    if p in PERIOD:
        return PERIOD[p]
    p = re.sub(r"^(design\+validation|design|validation|holdout) +", "", p).strip()
    p = re.sub(r"^(\d{4})-(\d{4})$", r"\1 to \2", p)
    p = re.sub(r"(\d{4})-(\d\d)-(\d\d)", lambda m: f"{MONTHS[int(m[2]) - 1]} {int(m[3])}, {m[1]}", p)
    return re.sub(r"(\d{4})-(\d\d)\b", lambda m: f"{MONTHS[int(m[2]) - 1]} {m[1]}", p)


CODE = re.compile(r"\b[A-Z]{1,2}\d+[a-z]?\b|>=|<=|\|| t [-+]?\d|gate[: ]?[\d.n(]|\b(ifly|limitmid|thr|sd|IBS|NR7|DIX|SMA|RSI|RV20|ATM|OTM|FOMC|CPI|IV|MTD|HYG|TLT|XLU|UUP|USO|EEM|opex|tp2|fade)\b", re.I)


def coded(rows):
    """What a reader would not understand: stop the build and write a name in test_names.py."""
    bad = [f"{r['id']} {f}: {r[f]}" for r in rows for f in ("rule", "later", "why", "period", "average", "tried") if r[f] and CODE.search(r[f].replace("S&P 500", ""))]
    if bad:
        raise SystemExit("codes left in the test names:\n" + "\n".join(bad[:40]) + f"\n{len(bad)} in all")


UNIT = dict(one_day_jump="days", stock_pick="days", report_season="quarters", morning_balance="days", cheap_options="buys", calm_stretch="buys", weekend="weekends", report_runup="reports", after_report="reports", insider_buys="signals", drop_market="drops")


def tried(r):
    """How many times, and of what: the registries count days in one family and trades in the next."""
    n, f, v = num(r["n"]), r["family"], r["variant"]
    unit = "moments" if f == "kalshi15m" and v.startswith("I ") else "times" if v.startswith("signal") else UNIT.get(f, "trades")
    return None if n is None else f"{int(n):,} {unit}"


def noted(r):
    """Later years that a registry row keeps in its notes."""
    f, s = r["family"], r["notes"]
    pair = r" ([+-]\d+(?:\.\d+)?) t ([+-]?\d+(?:\.\d+)?)"
    if f == "kalshi15m":
        m = re.search(r"holdout n (\d+) mean" + pair, s)
        return [f"new days: {100 * float(m[2]):+.1f} cents a contract, score {float(m[3]):.1f}, {int(m[1]):,} trades"] if m else []
    if f == "one_day_jump":
        m, a = re.search("holdout" + pair, s), re.search("nothing left out" + pair + " then" + pair, s)
        return [f"new days: {float(m[1]):+.1f}% of the price paid, score {float(m[2]):.1f}", f"with every day in: score {float(a[2]):.1f}, then {float(a[4]):.1f} on new days"]
    if f == "weekend":
        return [f"{a} to {b}: {abs(float(x)):.1f}% {'more' if float(x) < 0 else 'less'}, score {float(t):.1f}" for a, b, x, t in re.findall(r"(\d{4}) to (\d{4})" + pair, s)]
    if f in ("morning_balance", "drop_market"):
        unit = " points" if f == "morning_balance" else "%"
        return [f"{a} to {b}: {float(x):+.1f}{unit}, score {float(t):.1f}" for a, b, x, t in re.findall(r"(\d{4}) to (\d{4})" + pair, s)]
    if f == "report_season":
        m = re.search(r"2005 to 2026-10" + pair, s)
        return [f"2005 to Oct 2026: {float(m[1]):+.3f}% a day, score {float(m[2]):.1f}"]
    if f == "earnings_run":
        m = re.search(r"both years n (\d+) mean" + pair, s)
        return [f"2025 and 2026 together: {money(float(m[2]))}, score {float(m[3]):.1f}, {m[1]} trades"]
    if f == "drop_call":
        m = re.search(r"2018-21 ([+-]\d+\.\d+), 2022-26 ([+-]\d+\.\d+)", s)
        return [f"2018 to 2021: {money(float(m[1]))}", f"2022 to 2026: {money(float(m[2]))}"]
    return []


NO_WINS = ("signal|H3", "I ")  # the registry's win_rate holds something else in these rows


def tests():
    groups = collections.OrderedDict()
    for path, line, r in tested.registry():
        groups.setdefault((path, r["family"], r["variant"]), []).append((line, r))
    out = []
    for (path, fam, var), rows in groups.items():
        if fam not in OF:
            raise SystemExit(f"new kind of test, {fam}: describe it in KINDS, dashboard/build.py")
        k, (line, r) = OF[fam], rows[0]
        later = [f"{years(x['period'])}: {average(x) or 'no result'}" + (f", score {num(x['t_stat']):.2f}" if num(x["t_stat"]) is not None else "") + f", {tried(x)}" for _, x in rows[1:]] + noted(r)
        t, n, won = num(r["t_stat"]), num(r["n"]), None if var.startswith(NO_WINS) or fam == "morning_balance" else num(r["win_rate"])
        out.append(dict(id=f"{os.path.basename(path)}:{line}", kind=k[0], kind_name=k[2], rule=rule(r), score=None if t is None else round(t, 2), trades=None if n is None else int(n), tried=tried(r),
                        won=None if won is None else round(100 * won, 1), average=average(r), period=years(r["period"]), later=". ".join(x[:1].upper() + x[1:] for x in later) or None,
                        why=WHY.get((fam, var)), logged_as=var, verdict=r["verdict"], tested_on=r["date"][:10], passed=int(any(x["verdict"].strip() == "PASS" for _, x in rows))))
    missing = [x for x in out if x["score"] is not None and x["score"] >= 3 and not x["why"]]
    if missing:
        raise SystemExit("write in WHY why these broke: " + "; ".join(f"{x['id']} {x['logged_as']} {x['score']}" for x in missing))
    coded(out)
    return out


def kinds(rows):
    out = []
    for key, fams, name, what, end in KINDS:
        q = [r for r in rows if r["kind"] == key]
        s = [r["score"] for r in q if r["score"] is not None]
        out.append(dict(kind=key, name=name, what=what, ended=end, versions=len(q), best=max(s) if s else None, over_bar=sum(x >= 3 for x in s), first=min(r["tested_on"] for r in q), last=max(r["tested_on"] for r in q)))
    return out


def balance():
    out = []
    for r in csv.DictReader(open(os.path.join(ROOT, "desk/lab/strategies/morning_balance/result.csv"), newline="")):
        out.append(dict(level=r["level"], name=r["name"], period=dict(design="2005 to 2017", validation="2018 to 2022", holdout="2023 to April 2026")[r["period"]], days=int(r["days"]), came_back=round(float(r["touched_pct"]), 2), other_way=round(float(r["mirror_pct"]), 2),
                        difference=round(float(r["diff_points"]), 2), score=round(float(r["t"]), 2), average_move=round(float(r["avg_move_pct"]), 4)))
    return out


def words(day):
    return f"{MONTHS[int(day[5:7]) - 1]} {int(day[8:10])}"


def ideas():
    """The daily ideas and the up or down calls given to the user, with how each turned out."""
    out = []
    for r in csv.DictReader(open(os.path.join(ROOT, "desk/ideas.csv"), newline="")):
        out.append(dict(id=f"{r['date']} {r['symbol']}", date=r["date"], what=f"{NAMES.get(r['symbol'], r['symbol'])} {float(r['strike']):g} {r['kind']}, ends {words(r['expiry'])}", cost=num(r["cost"]),
                        chance=num(r["worst_hit"]), average=num(r["worst_avg"]), verdict=r["verdict"], result=num(r["result_usd"]), note=r["result_note"] or None))
    for r in csv.DictReader(open(os.path.join(ROOT, "desk/calls.csv"), newline="")):
        out.append(dict(id=f"{r['said_date']} {r['ticker']} {r['call']}", date=r["said_date"], what=f"{NAMES.get(r['ticker'], r['ticker'])} {r['call']} at the open on {words(r['judge_date'])}, my guess on direction, not a trade", cost=None, chance=None, average=None,
                        verdict=r["result"] or "waiting", result=None, note=f"{float(r['move_pct']):+.1f}%" if num(r["move_pct"]) is not None else None))
    return sorted(out, key=lambda r: r["date"], reverse=True)


def write(name, rows, source):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.abspath(__file__)) as f:
        code = f.read()
    path = os.path.join(OUT, name + ".json")
    with open(path, "w") as f:
        json.dump(dict(rows=rows, meta=[dict(label="build.py", value=code, type="code", lang="python"), dict(label="Made from", value=source)]), f, separators=(",", ":"), allow_nan=False)
    print(f"{name}: {len(rows)} rows, {os.path.getsize(path) // 1024} KB")


def main():
    write("spy_mornings", mornings(), "Robinhood option quotes saved at about 10:11am ET, desk/lab/gamma/snapshots and data/archive")
    write("spy_bars", bars(), "Robinhood 5-minute prices, data/archive/robinhood")
    t = tests()
    write("tests", t, "desk/registry.csv and the registries in desk/results")
    write("test_kinds", kinds(t), "the same registries, with how each kind ended from the pages in desk/results")
    write("trades", trades(), "paper_trading/real_trades.csv, checked against Robinhood's executions")
    write("ideas", ideas(), "desk/ideas.csv and desk/calls.csv")
    write("balance", balance(), "desk/lab/strategies/morning_balance/result.csv, two separate runs with the same numbers")


if __name__ == "__main__":
    main()
