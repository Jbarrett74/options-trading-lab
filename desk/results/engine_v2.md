# Engine v2 result (2026-12-15)

Verdict: v2 is adopted for IWM only. For SPY and QQQ it did not beat engine v1 in the one-time 2022+ check, so v1 stays for them. engine.set_iv_model("adopted") gives that mix.

Data: real Robinhood daily closes of expired monthly options, harvested by 9 agents (desk/lab/realopt/raw, plan in make_plan.py). Harvest stopped partway to save usage: 2,312 usable points, 1,521 on expiries 2018-2021 (fit) and 791 on expiries 2022-2026 (check, 17 expiries). Coverage is uneven: QQQ 2021-2023 and many even months are missing.
Closes are near end-of-day: the put-call-parity forward sits within about 0.15% (sd) of the stock close, median about 0 [Likely].

Fit (expiries before 2022 only): ln ATM vol = a + b ln(VIX) + c ln(rv20) + term; smile refit. Params frozen in commit dfce4c8 before the check.
Pre-2022 finding: real IWM ATM vol ran about 1.0-1.3x VIX; v1 used about 0.82x. v1 priced IWM ATM options about $0.39-$2.33 too cheap per share depending on year.

One-time check, expiries 2022+ (desk/lab/realopt/check_2022plus.txt). Price MAE $/share, v1 -> v2:
- IWM ATM 1.557 -> 0.550, OTM 0.540 -> 0.309. v2 clearly better. v2 is still about $0.39 too cheap at the money.
- QQQ ATM 0.465 -> 0.453 (tie), OTM 0.248 -> 0.310 (worse).
- SPY ATM 0.636 -> 0.617 (tie), OTM 0.217 -> 0.239 (worse).

Limits: closes are last trades, not quotes; American exercise ignored (ITM points dropped); no bid/ask history, so costs still come from the 2026 quote fit; no real intraday option prices exist beyond the last ~7-9 sessions (intraday_coverage.md); pre-2018 is model only.
