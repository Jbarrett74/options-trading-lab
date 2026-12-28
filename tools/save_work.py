"""Save finished work: raw pulls, the dashboard's data, every test, the privacy scan, commit, push, and proof that GitHub has it.

    python3 tools/save_work.py --check                                         everything but the commit and the push
    python3 tools/save_work.py -m "What changed" --trailer "Key: value" FILE [FILE ...]
    python3 tools/save_work.py -m "What changed" --trailer "Key: value" --all   after reading git status

Name the files. data/archive and dashboard/data are always added. Files that changed and were not named are listed, not saved. It stops at the first
failure and then nothing is committed. It never forces a push and never changes branch. Trailers come from the session's own
instructions, one --trailer for each line.
"""
import argparse, concurrent.futures as cf, glob, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAP = 1200
ALWAYS = ["data/archive", "dashboard/data"]


def run(*cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, errors="replace")


def tests():
    """(all passed, lines to print). Every test file at the same time, at most one per processor."""
    files = sorted(glob.glob(os.path.join(ROOT, "tests", "test_*.py")))
    with cf.ThreadPoolExecutor(min(os.cpu_count() or 2, 4)) as ex:
        done = list(ex.map(lambda f: (os.path.basename(f), run(sys.executable, "-m", "unittest", "-q", f)), files))
    bad = [(n, r) for n, r in done if r.returncode]
    return not bad, [f"tests: {len(done) - len(bad)} of {len(done)} files pass"] + [f"FAILED {n}\n{(r.stderr or r.stdout)[-1500:]}" for n, r in bad]


def push(branch):
    """Up to four retries when the network drops. Any other refusal is returned at once."""
    for wait in (2, 4, 8, 16, None):
        r = run("git", "push", "-u", "origin", branch)
        refused = any(w in r.stderr for w in ("rejected", "denied", "protected", "403", "pre-receive"))
        if r.returncode == 0 or refused or wait is None:
            return r
        time.sleep(wait)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("-m", "--message")
    ap.add_argument("--trailer", action="append", default=[])
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args(argv)
    if not a.check and not (a.message and (a.files or a.all)):
        ap.error("give -m and the files to save (or --all), or use --check")
    r = run(sys.executable, "tools/archive_pulls.py")
    print("pulls: " + (r.stdout.strip().splitlines() or ["no output"])[-1])
    if r.returncode:
        print(f"STOPPED, the pulls were not saved:\n{r.stderr[-1500:]}")
        return 1
    r = run(sys.executable, "dashboard/build.py")
    if r.returncode:                                                  # an old chart is no reason to lose work
        print("dashboard data: NOT rebuilt, the rest is still saved. " + ((r.stderr or r.stdout).strip().splitlines() or ["no output"])[-1])
    else:
        new = [os.path.basename(x) for x in run("git", "status", "--short", "dashboard/data").stdout.splitlines()]
        print("dashboard data: " + (f"changed, upload to the page (dashboard/README.md): {' '.join(new)}" if new else "nothing new for the page"))
    ok, lines = tests()
    print("\n".join(lines))
    with open(os.path.join(ROOT, "STATUS.md")) as f:
        print(f"STATUS.md: {len(f.read().split())} words of {CAP}")
    scan = run(sys.executable, "tools/privacy_scan.py")
    print("privacy scan: " + (scan.stdout.strip().splitlines() or ["no output"])[-1])
    if not ok or scan.returncode:
        print("STOPPED, nothing was committed. " + ("" if ok else "Fix the test first. ") + (scan.stdout[-1500:] if scan.returncode else ""))
        return 1
    if a.check:
        print(run("git", "status", "--short").stdout or "nothing changed")
        return 0
    r = run("git", "add", "-A") if a.all else run("git", "add", "--", *ALWAYS, *a.files)
    if r.returncode:
        print(f"STOPPED, nothing was committed: {r.stderr.strip()}")
        return 1
    only = [] if a.all else ["--", *ALWAYS, *a.files]          # a file staged earlier and not named here stays out of the commit
    if run("git", "diff", "--cached", "--quiet", *only).returncode:
        r = run("git", "commit", "-q", "-m", a.message + ("\n\n" + "\n".join(a.trailer) if a.trailer else ""), *only)
        if r.returncode:
            print(f"STOPPED at the commit: {(r.stderr or r.stdout).strip()}")
            return 1
        print(run("git", "show", "--stat", "--format=commit %h %s", "HEAD").stdout.strip())
    else:
        print("nothing new to commit")
    left = run("git", "status", "--short").stdout.rstrip()
    if left:
        print(f"NOT SAVED, changed but not named:\n{left}")
    branch = run("git", "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    r = push(branch)
    if r.returncode:
        print(f"STOPPED, committed here but NOT on GitHub: {r.stderr.strip()[-800:]}")
        return 1
    run("git", "fetch", "-q", "origin", branch)
    here, there = (run("git", "rev-parse", "--short", x).stdout.strip() for x in ("HEAD", f"origin/{branch}"))
    print(f"GitHub {branch} = {there}, here = {here}: " + ("saved." if here == there else "NOT THE SAME, look before saying it is saved."))
    return 0 if here == there else 1


if __name__ == "__main__":
    sys.exit(main())
