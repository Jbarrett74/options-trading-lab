"""What has been tested already, and how much of it. Reads the registries, specs, results and the idea list. No broker calls.

    python3 tools/tested.py gamma "last half hour"      registry rows, spec, result and idea lines, most words matched first
    python3 tools/tested.py --count                     rows, versions, how many were priced as option trades, and any PASS

Search before writing a plan, with two or three different wordings: near repeats got through on 12/23 because only the family
names were read. No hit does not prove an idea is new.
The count of versions priced as option trades was made by hand up to 12/27 (347 of the first 544, docs/evidence_check_2026-12-22.md
says how). After that a version counts when its max_loss is filled in, prediction markets left out.
"""
import argparse, csv, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BY_HAND, UNTIL = 347, "2026-12-27"
PAGES = ("desk/specs/*.md", "desk/results/*.md", "desk/notes/*.md", "docs/*.md")


def registry(root=ROOT):
    out = []
    for path in ["desk/registry.csv"] + sorted(os.path.relpath(p, root) for p in glob.glob(os.path.join(root, "desk/results/*_registry.csv"))):
        with open(os.path.join(root, path), newline="") as f:
            out += [(path, i, r) for i, r in enumerate(csv.DictReader(f), 2)]
    return out


def count(rows):
    v = {}
    for path, _, r in rows:
        v.setdefault((path, r["family"], r["variant"]), []).append(r)
    new = [rs for rs in v.values() if min(r["date"] for r in rs) > UNTIL and any(r["max_loss"].strip() for r in rs)
           and "kalshi" not in rs[0]["family"].lower()]
    return dict(rows=len(rows), versions=len(v), priced=BY_HAND + len(new), passed=sum(r["verdict"].strip() == "PASS" for _, _, r in rows))


def search(words, root=ROOT, rows=None):
    """[(words matched, where, text)], best first. A page line counts with the heading above it."""
    words, hits = [w.lower() for w in words], []
    score = lambda t: sum(w in t.lower() for w in words)  # noqa: E731
    for path, i, r in rows if rows is not None else registry(root):
        n = score(" ".join((r["family"], r["variant"], r["source"], r["notes"])))
        if n:
            hits.append((n, f"{path}:{i}", f"{r['family']} | {r['variant']} | {r['period']} | n {r['n'] or 'none'} | mean {r['mean_pnl'] or 'none'} | t {r['t_stat'] or 'none'} | {r['verdict']}"))
    for pat in PAGES:
        for path in sorted(glob.glob(os.path.join(root, pat))):
            head = ""
            with open(path, encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    if line.startswith("#"):
                        head = line.strip("# \n")
                    n = score(line)
                    if n and (n == len(words) or score(line + " " + head) == len(words)):
                        n = len(words)
                    if n:
                        at = min((line.lower().find(w) for w in words if w in line.lower()), default=0)
                        cut = max(0, at - 90)
                        hits.append((n, f"{os.path.relpath(path, root)}:{i}", re.sub(r"\s+", " ", ("..." if cut else "") + line[cut:cut + 260]).strip()))
    return sorted(hits, key=lambda h: (-h[0], not h[1].startswith("desk/registry") and "_registry" not in h[1]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("words", nargs="*")
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args(argv)
    if not a.words and not a.count:
        ap.error("give one or more words to search for, or --count")
    rows = registry()
    if a.count:
        c = count(rows)
        print(f"{c['rows']} rows, {c['versions']} versions, {c['priced']} of them priced as option trades. Passed every gate: {c['passed']}.")
    if a.words:
        words, hits = a.words, search(a.words, rows=rows)
        full = [h for h in hits if h[0] == len(words)]
        split = [p for w in words for p in re.split(r"[\s\-/]+", w) if p]
        if not full and split != words:  # a quoted phrase nobody wrote that way is not proof that the idea is new
            print(f"Nothing has {', '.join(words)}. Searching the single words instead.")
            words, hits = split, search(split, rows=rows)
            full = [h for h in hits if h[0] == len(words)]
        show = full[:a.top] or hits[:a.top]
        print(f"{len(full)} places have all of: {', '.join(words)}." + ("" if full else f" {len(hits)} have some of them, the closest first." if hits else " None has any of them. Try other words."))
        for n, where, text in show:
            print(f"- {where}  {text}")
        if len(full) > a.top:
            print(f"... {len(full) - a.top} more, use --top")
    return 0


if __name__ == "__main__":
    sys.exit(main())
