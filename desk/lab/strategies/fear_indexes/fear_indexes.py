"""Design stage of desk/specs/fear_indexes_2026-12-28.md: five rules on Cboe's other fear indexes, one SPY call or put at a time.

python3 fear_indexes.py         machinery checks, then every rule, about 10 seconds
Trades, costs and gates are the code of batch1224.py, unchanged. Read-only research: nothing here talks to a broker.
"""
import importlib.util, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "batch1224"))
import batch1224 as B
sp = importlib.util.spec_from_file_location("fear_signals", os.path.join(HERE, "signals.py")); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)


def run(start=F.START, end=F.END, ideas=F.IDEAS):
    rows, tr = [], []
    for k, (f, h) in ideas.items():
        x = B.trades({d: v for d, v in f().items() if start <= d <= end}, h, start, end); x.insert(0, "idea", k); rows.append(B.judge(k, x)); tr.append(x)
    return pd.DataFrame(rows), pd.concat(tr)


if __name__ == "__main__":
    B.checks(F.START, F.END); res, tr = run()
    pd.set_option("display.width", 220); print(res.round(2).to_string(index=False))
    print(tr.groupby(["idea", [d.year for d in tr.entry]]).r.agg(["count", "mean"]).round(1).unstack(0).to_string())
