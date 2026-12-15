"""H1: short iron butterfly on monthly expiries, entered at the close h sessions before expiry, held to expiry.
Stages: python3 h1.py thresholds | signal | option PERIOD   (PERIOD = design, validation, holdout)."""
import json, sys
from datetime import date
import numpy as np
import pandas as pd
from common import E, OUT, REF, period, monthly_expiries, sess_back, close, summarize, DESIGN
import os

TICKERS = ("SPY", "IWM")
HS = (1, 5)
THR_PATH = os.path.join(OUT, "h1_thresholds.json")


def entries(t, h, lo, hi):
    out = []
    for e in monthly_expiries():
        d = sess_back(e, h)
        if d is None or not (lo <= d <= hi) or e > E._sessions()[-1]:
            continue
        v, rv = E.vix(d), E.rv20_close(t, d)
        c0, cT = close(t, d), close(t, e)
        if v is None or rv is None or c0 is None or cT is None:
            continue
        iv2 = float(E.v2_atm(E.params_v2(), t, v, rv, float(h)))
        out.append(dict(ticker=t, h=h, entry=d, expiry=e, vix=v, rv20=rv, iv_v2=iv2, r=iv2 / rv, c0=c0, cT=cT))
    return out


def fly(K, W):
    return [(+1, K - W, "P"), (-1, K, "P"), (-1, K, "C"), (+1, K + W, "C")]


def trade(x, cost_mult=1.0, W_fixed=None):
    """Scaled-path trade. W chosen at cost x1.0 (largest 1..8 with conservative max loss <= $60)."""
    t = x["ticker"]
    s = REF[t] / x["c0"]
    S0, ST = REF[t], x["cT"] * s
    K = round(S0)
    when = (x["entry"], "16:00")
    W = W_fixed
    if W is None:
        for w in range(8, 0, -1):
            p = E.price_spread(t, S0, fly(K, w), when, x["expiry"], vix=x["vix"], cost_mult=1.0)
            if (w + p["entry"]) * 100 + 0.32 <= 60:
                W = w
                break
        if W is None:
            return None
    p = E.price_spread(t, S0, fly(K, W), when, x["expiry"], vix=x["vix"], cost_mult=cost_mult)
    val = E.settle_value(fly(K, W), ST)
    fees = 0.04 * cost_mult * 4
    pnl = (val - p["entry"]) * 100 - fees
    return dict(W=W, K=K, S0=S0, ST=ST, mid_credit=-p["mid"], cons_credit=-p["entry"],
                entry_cost=(p["entry"] - p["mid"]) * 100, payout=-val,
                max_loss=(W + p["entry"]) * 100 + 0.08 * cost_mult * 4, pnl=pnl)


def do_thresholds():
    thr = {}
    for t in TICKERS:
        for h in HS:
            r = np.array([x["r"] for x in entries(t, h, *DESIGN)])
            thr[f"{t}_{h}"] = dict(n=len(r), p33=float(np.percentile(r, 33)), p50=float(np.percentile(r, 50)))
    thr["note"] = ("r = v2 ATM IV (model_params_v2.json, tenor h sessions) / rv20 at the entry close. Percentiles over "
                   "all monthly-expiry entry dates 2005-2017, inputs only, computed before any P&L.")
    with open(THR_PATH, "w") as f:
        json.dump(thr, f, indent=1)
    print(json.dumps(thr, indent=1))


def gate_ok(x, g, thr):
    if g == 0:
        return True
    return x["r"] >= thr[f"{x['ticker']}_{x['h']}"][f"p{g}"]


def do_signal():
    thr = json.load(open(THR_PATH))
    rows = []
    for t in TICKERS:
        for h in HS:
            for x in entries(t, h, *DESIGN):
                tr = trade(x)
                if tr is None:
                    continue
                rows.append(dict(x, **tr))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "h1_signal_design.csv"), index=False)
    lines = ["H1 signal stage, design 2005-2017 only. edge = (mid credit - realized payout) x100 per fly; "
             "needed = mean entry cost + $0.16 fees. ratio = mean realized payout / mean mid credit."]
    for t in TICKERS:
        for h in HS:
            for g in (0, 33, 50):
                sub = df[(df.ticker == t) & (df.h == h)]
                sub = sub[[gate_ok(r, g, thr) for r in sub.to_dict("records")]]
                edge = (sub.mid_credit - sub.payout) * 100
                need = sub.entry_cost.mean() + 0.16
                lines.append(f"H1-{t[0]}{h}-{g}: n {len(sub)}, mid credit {sub.mid_credit.mean():.3f}, realized payout "
                             f"{sub.payout.mean():.3f}, ratio {sub.payout.mean() / sub.mid_credit.mean():.3f}, "
                             f"edge ${edge.mean():.2f} (t {edge.mean() / (edge.std(ddof=1) / np.sqrt(len(edge))):.2f}), "
                             f"needed ${need:.2f}, {'covers cost' if edge.mean() > need else 'below cost'}")
    txt = "\n".join(lines)
    open(os.path.join(OUT, "h1_signal_design.txt"), "w").write(txt + "\n")
    print(txt)


def do_option(per):
    from common import DESIGN as D, VALID as V, HOLD as H
    lo, hi = {"design": D, "validation": V, "holdout": H}[per]
    thr = json.load(open(THR_PATH))
    rows = []
    for t in TICKERS:
        for h in HS:
            for x in entries(t, h, lo, hi):
                tr = trade(x)
                if tr is None:
                    rows.append(dict(x, skipped="no W fits $60"))
                    continue
                tr15 = trade(x, 1.5, W_fixed=tr["W"])
                rows.append(dict(x, **tr, pnl_x15=tr15["pnl"], ev=",".join(E.events_between(x["entry"], x["expiry"]) or [])
                                 if x["entry"] >= E.EVENTS_START else "n/a"))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, f"h1_option_{per}.csv"), index=False)
    ok = df[df.get("skipped").isna()] if "skipped" in df else df
    lines = [f"H1 option stage, {per}. Conservative fills, held to expiry, scaled path. pnl per fly in $."]
    for t in TICKERS:
        for h in HS:
            for g in (0, 33, 50):
                sub = ok[(ok.ticker == t) & (ok.h == h)]
                sub = sub[[gate_ok(r, g, thr) for r in sub.to_dict("records")]]
                s = summarize(sub)
                lines.append(f"H1-{t[0]}{h}-{g}: n {s['n']}, mean ${s['mean']}, win {s['win']}, t {s['t']}, "
                             f"x1.5 mean ${sub.pnl_x15.mean():.2f}, max loss ${sub.max_loss.max():.2f}, "
                             f"avg W {sub.W.mean():.2f}, avg entry cost ${sub.entry_cost.mean():.2f}")
    sk = df["skipped"].notna().sum() if "skipped" in df else 0
    lines.append(f"skipped (no W fits): {sk}")
    txt = "\n".join(lines)
    open(os.path.join(OUT, f"h1_option_{per}.txt"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "thresholds":
        do_thresholds()
    elif cmd == "signal":
        do_signal()
    elif cmd == "option":
        do_option(sys.argv[2])
