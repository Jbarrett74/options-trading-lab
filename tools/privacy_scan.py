"""Look for private details in what is about to become public.

    python3 tools/privacy_scan.py            # lines added since origin/main, committed or not
    python3 tools/privacy_scan.py --all      # every tracked text file

Exit code 1 means something was found. It prints the file, the line and the kind of hit, never the
matched text. It cannot know names, so read the diff for those. data/archive is covered by
tests/test_archive_privacy.py.
"""
import argparse, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
OK_EMAIL = re.compile(r"^(noreply@anthropic\.com|[^@]*@(example\.(com|org)|users\.noreply\.github\.com))$|^git@", re.I)
KINDS = {
    "account number": re.compile(r"account[_ ]?(?:number|no|#)?\W{0,8}\d{9}(?!\d)", re.I),
    "nine-digit number": re.compile(r"(?<![\w.,:/-])\d{9}(?![\w.,-]|\.\d)"),
    "phone number": re.compile(r"(?<![\w.-])\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?![\w-])"),
    "key or token": re.compile(r"\b(?:ghp_|gho_|github_pat_|sk-ant-|sk-proj-|xox[bp]-|AKIA)[A-Za-z0-9_-]{8,}|-----BEGIN [A-Z ]*PRIVATE KEY"),
    "broker approval setting": re.compile(r"customer_approval_required\W{1,6}(?:true|false)", re.I),
}
SKIP = re.compile(r"^(data/archive/|.*\.(gz|png|jpg|pdf)$)")
DATA = re.compile(r"\.(csv|json|jsonl)$")   # long whole numbers are volumes there


def hits(line, path=""):
    out = [k for k, r in KINDS.items() if r.search(line) and not (k == "nine-digit number" and DATA.search(path))]
    if any(not OK_EMAIL.search(m) for m in EMAIL.findall(line)):
        out.append("email address")
    return out


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, errors="replace", check=True).stdout


def added():
    path, n = "", 0
    for l in git("diff", "--unified=0", "--no-color", "origin/main").splitlines():
        if l.startswith("+++ "):
            path = l[6:] if l.startswith("+++ b/") else ""
        elif l.startswith("@@"):
            n = int(re.search(r"\+(\d+)", l).group(1)) - 1
        elif l.startswith("+"):
            n += 1
            yield path, n, l[1:]
    for p in git("ls-files", "--others", "--exclude-standard").splitlines():
        yield from whole(p)


def whole(p):
    if SKIP.search(p):
        return
    try:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            for i, l in enumerate(f, 1):
                yield p, i, l
    except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
        return


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    rows = (r for p in git("ls-files").splitlines() for r in whole(p)) if a.all else added()
    lines = found = 0
    for p, n, l in rows:
        if not p or SKIP.search(p):
            continue
        lines += 1
        for k in hits(l, p):
            found += 1
            print(f"{p}:{n}: {k}")
    print(f"{lines} lines scanned, {found} found")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
