"""Dates and times of every results filing (8-K, item 2.02) for the stocks of two price files, from data.sec.gov. Under 8 requests a second, generic client name.
Writes filings.csv (symbol,cik,accepted_utc) and missing.txt. Run: python3 -I filings.py <folder with the lists> <folder for the answers> <prices.csv> <names.txt>"""
import csv, gzip, json, os, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
LISTS, OUT, PRICES, NAMES = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); lock, last = threading.Lock(), [0.0]


def get(name):
    p = os.path.join(OUT, name + ".gz")
    if os.path.exists(p): return json.loads(gzip.open(p).read())
    for k in range(4):
        with lock:
            w = last[0] + 0.14 - time.time()
            if w > 0: time.sleep(w)
            last[0] = time.time()
        try:
            r = urllib.request.urlopen(urllib.request.Request("https://data.sec.gov/submissions/" + name, headers={"User-Agent": "research-script/1.0", "Accept-Encoding": "gzip"}), timeout=40); b = r.read()
            if r.headers.get("Content-Encoding") == "gzip": b = gzip.decompress(b)
            d = json.loads(b); f = d["filings"]["recent"] if "filings" in d else d
            keep = dict(rows=[(f["acceptanceDateTime"][i], f["items"][i]) for i, x in enumerate(f["form"]) if x in ("8-K", "8-K/A") and x == "8-K" and "2.02" in (f["items"][i] or "")], older=[(x["name"], x["filingFrom"], x["filingTo"]) for x in d.get("filings", {}).get("files", [])], tickers=d.get("tickers", []), name=d.get("name", ""))
            gzip.open(p, "wt").write(json.dumps(keep)); return keep
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3 * (k + 1))
        except Exception: time.sleep(2 * (k + 1))
    return None


def one(job):
    s, cik = job; d = get(f"CIK{cik}.json")
    if d is None: return s, cik, None
    rows = list(d["rows"])
    for n, a, b in d["older"]:
        if b >= "2012-06-01":
            o = get(n)
            if o is None: return s, cik, None
            rows += o["rows"]
    return s, cik, sorted({r[0] for r in rows if r[0] >= "2012-06-01"})


syms = sorted({r["Name"] for r in csv.DictReader(open(PRICES))} | {x.strip() for x in open(NAMES) if x.strip()})
m = {k.upper(): v for k, v in json.load(open(os.path.join(LISTS, "ticker_to_cik.json"))).items()}
for r in csv.DictReader(open(os.path.join(LISTS, "constituents.csv"))): m[r["Symbol"].upper()] = r["CIK"].zfill(10)
find = lambda s: m.get(s) or m.get(s.replace(".", "-")) or m.get(s.replace("-", "."))
jobs = [(s, find(s)) for s in syms if find(s)]; none = [s for s in syms if not find(s)]; bad = []
t0 = time.time(); n = 0
with open(os.path.join(OUT, "..", "filings.csv"), "w", newline="") as f, ThreadPoolExecutor(6) as ex:
    w = csv.writer(f); w.writerow(["symbol", "cik", "accepted_utc"])
    for s, c, r in ex.map(one, jobs):
        if r is None: bad.append(s); continue
        for a in r: w.writerow([s, c, a]); n += 1
open(os.path.join(OUT, "..", "missing.txt"), "w").write("no company number: " + " ".join(none) + "\nno answer: " + " ".join(bad) + "\n")
print(f"{len(syms)} symbols, {len(jobs)} with a company number, {len(none)} without, {len(bad)} no answer, {n} results filings, {time.time() - t0:.0f} s")
