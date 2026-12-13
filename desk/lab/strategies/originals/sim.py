"""Option-stage simulator for the originals family (spec: desk/specs/claude_originals.md).
Uses desk/lab/engine.py pricing. Exits checked at daily closes. Hold-to-expiry settles at intrinsic, no exit fee.
Every trade is also priced in its mirror direction (bull <-> bear, same distance from spot) for the
random-direction baseline: baseline mean = average of the two directions (expected value of a coin flip)."""
import math
from datetime import date, timedelta

import numpy as np
import pandas as pd

from common import E, features, signal_mask, period_of

CAP = 60.0
FEE = E.FEE
_feat = {}


def feat(tk):
    if tk not in _feat:
        _feat[tk] = features(tk)
    return _feat[tk]


def entry_time(tk):
    return "10:07" if tk == "SPY" else "09:30"


def pick_expiry(tk, sess, i_entry, H):
    for j in range(i_entry + H, min(i_entry + H + 6, len(sess))):
        ok, _ = E.expiry_listed(tk, sess[i_entry], sess[j])
        if ok:
            return j
    return None


def legs_for(kind, S, W, step):
    """kind: bullcall, bearput (debit, OTM legs); bullput, bearcall (credit, OTM short at the money);
    ifly (short straddle at round(S), wings +-W)."""
    if kind == "bullcall":
        k = math.ceil(S) + step
        return [(1, k, "C"), (-1, k + W, "C")]
    if kind == "bearput":
        k = math.floor(S) - step
        return [(1, k, "P"), (-1, k - W, "P")]
    if kind == "bullput":
        k = math.floor(S) + step
        return [(-1, k, "P"), (1, k - W, "P")]
    if kind == "bearcall":
        k = math.ceil(S) - step
        return [(-1, k, "C"), (1, k + W, "C")]
    if kind == "ifly":
        k = round(S)
        return [(-1, k, "C"), (-1, k, "P"), (1, k + W, "C"), (1, k - W, "P")]
    raise ValueError(kind)


def max_loss(legs, entry_cost, cm=1.0):
    lo, _ = E._payoff_bounds(legs)
    return (entry_cost - lo) * 100 + 2 * FEE * cm * len(legs)


def fit(kind, tk, S, when, exp, W):
    """Cap-fit: step strikes (OTM for debit, toward the money for credit) until max loss <= $60 at cost x1.0."""
    if kind == "ifly":
        for w in range(8, 1, -1):
            legs = legs_for(kind, S, w, 0)
            p = E.price_spread(tk, S, legs, when, exp)
            if max_loss(legs, p["entry"]) <= CAP:
                return legs, w, 0
        return None, None, None
    for step in range(0, 11):
        legs = legs_for(kind, S, W, step)
        p = E.price_spread(tk, S, legs, when, exp)
        if kind in ("bullput", "bearcall") and p["entry"] >= 0:
            continue  # no credit
        if kind in ("bullcall", "bearput") and p["entry"] <= 0:
            return None, None, None
        if max_loss(legs, p["entry"]) <= CAP:
            return legs, W, step
    return None, None, None


def is_monthly(x):
    """Third Friday, or the Thursday before it when that Friday is an exchange holiday."""
    if x.weekday() == 4 and 15 <= x.day <= 21:
        return True
    fri = x + timedelta(days=1)
    return x.weekday() == 3 and 15 <= fri.day <= 21 and fri not in E._session_index()


MIRROR = {"bullcall": "bearput", "bullput": "bearcall", "bearput": "bullcall", "bearcall": "bullput"}


def mirror_legs(kind, legs, S):
    """Mirror strikes around spot: same distances, opposite direction."""
    out = []
    for q, k, cp in legs:
        d = k - S
        k2 = (math.floor(S - d + 1e-9) if d > 0 else math.ceil(S - d - 1e-9))
        out.append((q, k2, "P" if cp == "C" else "C"))
    return out


def trade_pnl(tk, legs, d_entry, exp, S0, tp_mult=None, cm=1.0, sess=None, i0=None, iexp=None):
    """P&L in dollars per spread (fees included). tp_mult: close at a daily close when the conservative close
    value >= tp_mult x debit (debit structures only)."""
    when = (d_entry, entry_time(tk))
    p0 = E.price_spread(tk, S0, legs, when, exp, cost_mult=cm)
    fees = FEE * cm * len(legs)
    dd = E._daily(tk)
    if tp_mult is not None and p0["entry"] > 0:
        for j in range(i0, iexp):  # daily closes from entry day up to the day before expiry
            dj = sess[j]
            Sc = float(dd.loc[dj, "close"])
            pv = E.price_spread(tk, Sc, legs, (dj, "16:00"), exp, cost_mult=cm)
            if pv["exit"] >= tp_mult * p0["entry"]:
                return (pv["exit"] - p0["entry"]) * 100 - 2 * fees, "tp", dj, p0
    ST = float(dd.loc[exp, "close"])
    return (E.settle_value(legs, ST) - p0["entry"]) * 100 - fees, "expiry", exp, p0


def run(cfg, period="design", do_mirror=True):
    """cfg: dict(hyp, ticker, kind, W, H, signal (name or 'opex' or 'gate:x'), exit ('hold'|'tp2'))."""
    tk = cfg["ticker"]
    d = feat(tk)
    sess = list(d.index)
    ent = d.entry.values
    n = len(sess)
    if cfg["signal"] == "opex":
        mask = np.zeros(n, bool)
        for i in range(1, n):
            # signal "day t" = last session of the previous week; entry = first session of an opex week
            if sess[i].isocalendar()[:2] != sess[i - 1].isocalendar()[:2]:
                wk = [x for x in sess[i:i + 5] if x.isocalendar()[:2] == sess[i].isocalendar()[:2]]
                mask[i - 1] = any(is_monthly(x) for x in wk)
    elif cfg["signal"].startswith("gate:"):
        g = cfg["signal"][5:]
        mask = np.zeros(n, bool)
        vr = d.vrp_ratio.values
        for i in range(1, n):
            if sess[i].isocalendar()[:2] != sess[i - 1].isocalendar()[:2]:
                mask[i - 1] = True if g == "none" else (vr[i - 1] >= float(g))
    else:
        mask = signal_mask(d, cfg["signal"])
    rows = []
    free_from = 0
    for i in range(n - 1):
        if not mask[i] or i + 1 < free_from:
            continue
        ie = i + 1
        de = sess[ie]
        if period_of(de) != period or np.isnan(ent[ie]):
            continue
        if cfg["signal"] == "opex":
            # expiry = the monthly in this week
            iexp = next((j for j in range(ie, min(ie + 5, n)) if is_monthly(sess[j])), None)
            if iexp is None or iexp == ie:
                continue
        else:
            iexp = pick_expiry(tk, sess, ie, cfg["H"])
        if iexp is None:
            continue
        exp = sess[iexp]
        S0 = float(ent[ie])
        when = (de, entry_time(tk))
        legs, W, step = fit(cfg["kind"], tk, S0, when, exp, cfg["W"])
        if legs is None:
            continue
        tp = 2.0 if cfg.get("exit") == "tp2" else None
        r = dict(entry=de, expiry=exp, S0=S0, legs=str(legs), W=W, step=step)
        for cm, tag in ((1.0, ""), (1.5, "_x15")):
            pnl, why, dx, p0 = trade_pnl(tk, legs, de, exp, S0, tp, cm, sess, ie, iexp)
            r["pnl" + tag] = pnl
            if tag == "":
                r.update(reason=why, exit=dx, entry_cost=p0["entry"], entry_mid=p0["mid"],
                         max_loss=max_loss(legs, p0["entry"]), vix=p0["legs"][0]["vix"])
        if do_mirror and cfg["kind"] in MIRROR:
            ml = mirror_legs(cfg["kind"], legs, S0)
            pm, _, dxm, _ = trade_pnl(tk, ml, de, exp, S0, tp, 1.0, sess, ie, iexp)
            r["pnl_mirror"] = pm
        rows.append(r)
        free_from = sess.index(r["exit"]) + 1  # next entry after the exit date (signal at exit close ok)
    return pd.DataFrame(rows)


def summarize(t, col="pnl"):
    if len(t) == 0:
        return dict(n=0)
    x = t[col].values
    out = dict(n=len(x), win_rate=(x > 0).mean(), mean_pnl=x.mean(), median_pnl=np.median(x),
               t_stat=x.mean() / (x.std(ddof=1) / math.sqrt(len(x))) if len(x) > 1 else np.nan,
               cost_x15_mean=t["pnl_x15"].mean(), worst=x.min(), max_loss_max=t["max_loss"].max(),
               mean_entry_cost=t.entry_cost.mean())
    if "pnl_mirror" in t:
        out["random_dir_mean"] = (0.5 * (t.pnl + t.pnl_mirror)).mean()
    return out
