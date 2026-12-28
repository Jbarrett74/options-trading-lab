"""Prepares the documents of the page "Trading desk, live" for db_write_files. Sends nothing itself.

    python3 dashboard/pack.py data spy_mornings=/_blob/ID spy_bars=/_blob/ID ...   the data sources whose files were just uploaded
    python3 dashboard/pack.py page                                                 the page files and the live sources
    python3 dashboard/pack.py stale                                                names the data files that the page does not have yet
The first two print one line for each document: its path, the file that holds it, and its size. Everything lands in
dashboard/private/out, which git ignores. "data" also notes in dashboard/uploaded.json which version of each file went up. A document that exists needs ifVersion from db_get or db_list. The steps are in dashboard/README.md.
"""
import hashlib, json, os, sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "private", "out")
UP = os.path.join(HERE, "uploaded.json")
LIVE = {
    "open_trades": ("Open trades and sell orders", "Positions, waiting orders and option prices of the one account Claude may trade in.", "get_accounts", {}),
    "spy_now": ("SPY options now", "SPY option prices with Robinhood's own delta, gamma and theta, for the next five end dates.", "get_equity_quotes", {"symbols": ["SPY"]}),
    "spy_today": ("SPY prices now", "SPY in 5-minute steps for the last few sessions.", "get_equity_quotes", {"symbols": ["SPY"]}),
}
STORE = {
    "work": ("What Claude is doing", "One row for each job since Dec 27, written while it runs.", "data/desk/work"),
    "verdicts": ("Claude's calls", "One row for each part of the page.", "data/desk/verdicts"),
}
FILES = {
    "spy_mornings": ("SPY options, saved mornings", "Every option in the map of each market morning, pulled from Robinhood a little after 10am ET."),
    "spy_bars": ("SPY prices, saved days", "SPY in 5-minute steps from Robinhood, saved after each session."),
    "trades": ("Closed trades", "Robinhood's filled orders, checked against the ledger."),
    "ideas": ("Daily ideas", "The best trade of each day, its odds and what Claude said."),
    "tests": ("Every tested rule", "One row for each version of a rule, the bad ones included."),
    "test_kinds": ("Kinds of rules", "What each kind of rule was and how it ended."),
    "balance": ("21-year test of the morning prices", "How often SPY came back to each level, 2005 to April 2026."),
    "agents": ("Helper log up to Dec 27", "What each helper was asked and what it found, from the chat log, in Claude's words."),
}
PAGE = {"day": "now", "exp": 5, "mday": "now", "trade": None, "move": 0, "when": 0, "swing": 0, "kind": "own", "outcome": None}


def mark(name):
    """A short fingerprint of a data file, or None for the helper log, which is not in this repo."""
    path = os.path.join(HERE, "data", name + ".json")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()[:16]


def uploaded():
    try:
        with open(UP) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def stale():
    there = uploaded()
    return [n for n in FILES if mark(n) and mark(n) != there.get(n)]


def put(path, doc):
    os.makedirs(OUT, exist_ok=True)
    text = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    size = len(text.encode())
    if size > 250_000:
        sys.exit(f"{path} is {size:,} bytes, and one document holds at most 256 KB")
    name = os.path.join(OUT, path.replace("/", "__") + ".json")
    with open(name, "w") as f:
        f.write(text)
    print(f"{path}  {name}  {size:,} bytes")


def main(argv):
    if argv[:1] == ["data"] and len(argv) > 1:
        now, there = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), uploaded()
        for pair in argv[1:]:
            name, _, url = pair.partition("=")
            if name not in FILES or not url.startswith("/_blob/"):
                sys.exit(f"cannot use {pair!r}: known files are {', '.join(FILES)}, and the url starts with /_blob/")
            title, what = FILES[name]
            put(f"datasets/{name}", dict(title=title, description=what, source=dict(kind="file", url=url, name=name + ".json", format="json"), updated=dict(at=now, by="Claude")))
            if mark(name):
                there[name] = mark(name)
        with open(UP, "w") as f:
            json.dump(there, f, indent=1, sort_keys=True)
            f.write("\n")
    elif argv == ["stale"]:
        print("the page is missing the newest " + ", ".join(stale()) + ": dashboard/README.md, Refresh" if stale() else "the page has every data file")
    elif argv == ["page"]:
        put("dash/meta", dict(title="Trading desk, live", lang="en"))
        put("dash/params", PAGE)
        for name, (title, what, tool, args) in LIVE.items():
            put(f"datasets/{name}", dict(title=title, description=what, source=dict(kind="call", connector="Robinhood Trading", tool=tool, args=args)))
        for name, (title, what, path) in STORE.items():
            put(f"datasets/{name}", dict(title=title, description=what, source=dict(kind="store", path=path)))
        for name in sorted(os.listdir(os.path.join(HERE, "page"))):
            put(f"files/{name}", dict(text=open(os.path.join(HERE, "page", name)).read()))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
