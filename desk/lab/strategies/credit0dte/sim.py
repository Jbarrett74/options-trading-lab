"""Same-day (0DTE) vertical simulator on the CORRECTED SPY intraday path (common.intraday_table), priced with
the calibrated engine functions (engine._price_arrays, half_width, _quote). Logic mirrors
engine.simulate_spread for same-day trades: entry at the open of the first bar at/after entry time with
conservative fills, marks at every bar close after entry with vix_est on that bar, stop / target checked on the
conservative close value, filled at that bar's conservative value, time exit at the last bar closing at or
before the exit time. Fees $0.04 x cost_mult per contract per leg each way. P&L in dollars per spread.
Checked against engine.simulate_vertical on 2026 5-minute days (where the engine's data is right): see
check_sim.py."""
import numpy as np
from common import E, intraday_table

P = E.params()
W_ON, BETA = P["w_on"], P["beta_vix"]


def _quotes(S, K, is_call, minutes, vix, cost_mult):
    minutes = np.asarray(minutes, float)
    frac = np.clip((960 - minutes) / 390.0, 0, 1)
    tau = np.maximum((1 - W_ON) * frac, 1.0 / 390)
    T = np.maximum((960 - minutes) * 60.0 / (365 * 86400), 1e-6)
    mid, sig, z, _ = E._price_arrays("SPY", np.asarray(S, float), K, is_call, tau, T, vix)
    half = E.half_width("SPY", mid, z, tau)
    bid, ask = E._quote(mid, half, cost_mult)
    return bid, ask, mid


class Day:
    """One session's bars and the no-look-ahead VIX inputs."""
    def __init__(self, d, vix_prev, prev_close, scale_to=None):
        """scale_to: if set (e.g. 700), multiply the whole session path and the prior close by
        scale_to / prior close, so $1 strikes are as wide (in %) as they are at today's SPY price. Model prices
        scale with spot (h0 is about 0 for SPY), so P&L is in today's dollars per spread."""
        a, idx = intraday_table()
        s, e = idx[d]
        k = 1.0 if scale_to is None else scale_to / prev_close
        self.d, self.m, self.o, self.c, self.res = d, a["m"][s:e], a["o"][s:e] * k, a["c"][s:e] * k, a["res"][s:e]
        self.end = self.m + self.res
        self.vix_prev, self.prev_close = vix_prev, prev_close * k

    def spot(self, minute):
        k = np.searchsorted(self.m, minute)
        return float(self.o[k]) if k < len(self.m) else None

    def vix(self, S, level=1.0):
        return self.vix_prev * (np.asarray(S) / self.prev_close) ** BETA * level

    def entry_quote(self, short_k, long_k, cp, minute, cost_mult=1.0, level=1.0, hw_mult=1.0):
        """Conservative credit (positive = received) and mid credit for a short vertical opened at minute."""
        S0 = self.spot(minute)
        v = self.vix(S0, level)
        ic = cp == "C"
        bs, as_, ms = _quotes(S0, short_k, ic, minute, v, cost_mult * hw_mult)
        bl, al, ml = _quotes(S0, long_k, ic, minute, v, cost_mult * hw_mult)
        return float(bs - al), float(ms - ml), S0

    def run(self, short_k, long_k, cp, minute, exit_minute, tp_frac=None, stop_mult=None, cost_mult=1.0,
            level=1.0, trigger="conservative", hw_mult=1.0):
        """hw_mult scales the modeled bid/ask half-width only (fees unchanged)."""
        credit, mid_credit, S0 = self.entry_quote(short_k, long_k, cp, minute, cost_mult, level, hw_mult)
        fees_open = E.FEE * cost_mult * 2
        sel = (self.end > minute) & (self.end <= exit_minute)
        t, S = self.end[sel].astype(float), self.c[sel].astype(float)
        out = dict(date=self.d, S0=S0, short_k=short_k, long_k=long_k, cp=cp, credit=credit, mid_credit=mid_credit,
                   vix_entry=float(self.vix(S0, 1.0)),
                   max_loss=round((abs(short_k - long_k) - credit) * 100 + 2 * fees_open, 4))
        if len(t) == 0:
            out.update(ok=False)
            return out
        v = self.vix(S, level)
        ic = cp == "C"
        bs, as_, ms = _quotes(S, short_k, ic, t, v, cost_mult * hw_mult)
        bl, al, ml = _quotes(S, long_k, ic, t, v, cost_mult * hw_mult)
        cons = bl - as_                      # value to close: sell long at bid, buy short at ask
        pnl = (cons if trigger == "conservative" else (ml - ms)) + credit
        cond = np.zeros(len(t), bool)
        reason = np.array([""] * len(t), dtype=object)
        if tp_frac is not None:
            c = pnl >= tp_frac * credit
            reason[c & ~cond] = "tp"; cond |= c
        if stop_mult is not None:
            c = pnl <= -(stop_mult - 1.0) * credit
            reason[c & ~cond] = "sl"; cond |= c
        k = np.flatnonzero(cond)
        i = int(k[0]) if len(k) else len(t) - 1
        out.update(ok=True, reason=reason[i] if len(k) else "time", exit_min=int(t[i]), exit_spot=float(S[i]),
                   exit_value=float(cons[i]), pnl=round(float((cons[i] + credit) * 100 - 2 * fees_open), 4),
                   min_spot=float(S.min()))
        return out
