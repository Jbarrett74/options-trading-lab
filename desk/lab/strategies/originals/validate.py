"""Validation (2018-2022) or holdout (2023+) for the 4 pre-chosen finalists. Run once per period.
Usage: python3 validate.py validation | holdout"""
import sys
import pandas as pd
import sim
from common import OUT

FINALISTS = {
    "F1": dict(hyp="H1", ticker="IWM", kind="bullcall", W=2, H=4, signal="ret<=-1.5", exit="tp2"),
    "F2": dict(hyp="H1", ticker="IWM", kind="bullcall", W=2, H=4, signal="ret<=-1.0", exit="tp2"),
    "F3": dict(hyp="H2", ticker="IWM", kind="bullcall", W=2, H=0, signal="opex", exit="hold"),
    "F4": dict(hyp="H5", ticker="IWM", kind="bullput", W=2, H=4, signal="ret<=-1.5", exit="hold"),
}


def name(c):
    return f"{c['hyp']}|{c['ticker']}|{c['kind']}|W{c['W']}|{c['signal']}|{c['exit']}"


if __name__ == "__main__":
    period = sys.argv[1]
    only = sys.argv[2].split(",") if len(sys.argv) > 2 else list(FINALISTS)
    label = {"validation": "validation 2018-2022", "holdout": "holdout 2023-2026"}[period]
    rows = []
    for f in only:
        c = FINALISTS[f]
        t = sim.run(c, period)
        t.to_csv(f"{OUT}/trades_{period}_{f}.csv", index=False)
        s = sim.summarize(t)
        ok = s["mean_pnl"] > 0 and s["cost_x15_mean"] > 0
        rows.append(dict(finalist=f, variant=name(c), period_label=label, **s,
                         verdict=("pass " if ok else "fail ") + period,
                         notes=f"random-direction mean {s['random_dir_mean']:.2f}; median {s['median_pnl']:.2f}; worst {s['worst']:.2f}"))
    df = pd.DataFrame(rows)
    df.to_csv(f"{OUT}/finalists_{period}.csv", index=False, float_format="%.3f")
    pd.set_option("display.width", 250)
    print(df.drop(columns=["notes"]).round(3).to_string())
