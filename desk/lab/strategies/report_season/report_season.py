"""Test 3 of desk/specs/closest_kinds_2026-12-27.md: does the whole US market rise more in reporting season?
    python3 -I report_season.py <F-F_Research_Data_Factors_daily.csv>
Data: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip (market return above Treasury bills, % a day)."""
import math, sys
from datetime import date
import numpy as np

rows = []
for l in open(sys.argv[1], encoding="latin-1"):
    p = l.split(",")
    if len(p) >= 5 and p[0].strip().isdigit() and len(p[0].strip()) == 8:
        s = p[0].strip(); rows.append((date(int(s[:4]), int(s[4:6]), int(s[6:])), float(p[1])))
assert rows == sorted(rows) and len({r[0] for r in rows}) == len(rows)
day_of_quarter = lambda d: (d - date(d.year, 3 * ((d.month - 1) // 3) + 1, 1)).days + 1
Q = {}
for (p, _), (d, r) in zip(rows, rows[1:]):
    q = (d.year, (d.month - 1) // 3 + 1); Q.setdefault(q, ([], []))[0 if 8 <= day_of_quarter(p) <= 35 else 1].append(r)


def line(name, a, b, out=True):
    x = [(np.mean(s), np.mean(o)) for q, (s, o) in sorted(Q.items()) if a <= q[0] <= b and len(s) >= 10 and len(o) >= 20]; x = np.array(x); d = x[:, 0] - x[:, 1]; t = d.mean() / (d.std(ddof=1) / math.sqrt(len(d)))
    if out: print(f"{name:34s} quarters {len(d):3d} | in season {x[:,0].mean():+.4f}% a session, other sessions {x[:,1].mean():+.4f}% | difference {d.mean():+.4f}%, t {t:+.2f} | quarters ahead {100*(d>0).mean():.0f}%")
    return d.mean(), t


if __name__ == "__main__":
    print("sessions", len(rows), rows[0][0], "to", rows[-1][0], "| sessions in season per quarter", round(np.mean([len(v[0]) for v in Q.values()]), 1))
    m, t = line("S1, 1970 to 2004 (the test)", 1970, 2004); a, _ = line("  1970 to 1987", 1970, 1987); b, _ = line("  1988 to 2004", 1988, 2004)
    print("VERDICT S1:", "PASS" if a > 0 and b > 0 and t >= 3 else "hint, paper trades only" if a > 0 and b > 0 and t >= 2 else "fail")
    print("For information, cannot change the verdict:"); line("  1926 to 1969", 1926, 1969); line("  2005 to October 2026", 2005, 2026)
    for k in (1, 2, 3, 4):
        x = [(np.mean(s) - np.mean(o)) for q, (s, o) in Q.items() if q[1] == k and 1970 <= q[0] <= 2004 and len(s) >= 10 and len(o) >= 20]; print(f"  quarter {k}, 1970 to 2004: difference {np.mean(x):+.4f}% a session, n {len(x)}")
