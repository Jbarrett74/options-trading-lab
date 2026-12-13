"""Option stage, DESIGN period only (2005-2017). 54 pre-registered variants (desk/specs/claude_originals.md)."""
import sys
from multiprocessing import Pool

import pandas as pd

import sim
from common import OUT

SIGS = ["ret<=-1.0", "ret<=-1.5"]  # chosen at the signal stage (top 2 by mean design t across tickers, H=4)
TK = ["SPY", "QQQ", "IWM"]


def variants():
    v = []
    for s in SIGS:
        for tk in TK:
            for W in (1, 2):
                for ex in ("hold", "tp2"):
                    v.append(dict(hyp="H1", ticker=tk, kind="bullcall", W=W, H=4, signal=s, exit=ex))
    for s in SIGS:
        for tk in TK:
            for W in (1, 2):
                v.append(dict(hyp="H5", ticker=tk, kind="bullput", W=W, H=4, signal=s, exit="hold"))
    for tk in TK:
        for W in (1, 2):
            v.append(dict(hyp="H2", ticker=tk, kind="bullcall", W=W, H=0, signal="opex", exit="hold"))
    for g in ("none", "1.15", "1.3", "1.5"):
        for tk in TK:
            v.append(dict(hyp="H3", ticker=tk, kind="ifly", W=0, H=4, signal="gate:" + g, exit="hold"))
    return v


def name(c):
    return f"{c['hyp']}|{c['ticker']}|{c['kind']}|W{c['W']}|{c['signal']}|{c['exit']}"


def one(c):
    t = sim.run(c, "design")
    t.to_csv(f"{OUT}/trades_design_{name(c).replace('|', '_').replace('<=', 'le')}.csv", index=False)
    s = sim.summarize(t)
    return dict(variant=name(c), **c, **s)


if __name__ == "__main__":
    vs = variants()
    with Pool(4) as p:
        res = p.map(one, vs)
    df = pd.DataFrame(res)
    # H3 baseline = ungated version of the same ticker
    for tk in TK:
        base = df[(df.hyp == "H3") & (df.ticker == tk) & (df.signal == "gate:none")].mean_pnl.values[0]
        df.loc[(df.hyp == "H3") & (df.ticker == tk), "random_dir_mean"] = base
    df.to_csv(f"{OUT}/option_stage_design.csv", index=False, float_format="%.3f")
    pd.set_option("display.width", 250)
    cols = ["variant", "n", "win_rate", "mean_pnl", "median_pnl", "t_stat", "cost_x15_mean", "random_dir_mean",
            "worst", "max_loss_max", "mean_entry_cost"]
    print(df[cols].round(3).to_string())
