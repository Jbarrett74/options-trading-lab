Engine v2: method, no-look-ahead rules, known limits (written 2026-12-14)

Files
- realopt/build_points.py: real expired-option closes -> iv_points.csv (implied vol per close).
- realopt/fit_v2.py: fits the v2 surface on expiries before 2022-01-01 and writes data/model_params_v2.json.
  "fit_v2.py --check" is the pre-registered one-time score on expiries 2022-01-01 onward. It prints errors only and
  never refits or writes.
- engine.py: set_iv_model("v1"|"v2"). The default is "v1", so every earlier result reproduces bit for bit
  (test_engine_v2.py checks this against outputs saved before the edit).
- test_engine_v2.py: synthetic recovery tests, the v1 bit-identity test, the v2 engine paths, and the
  2022+ filter and check-mode tests.

Model
- Time: tau = trading sessions to the expiry close (engine clock), x = ln(tau/21).
- ATM level, per ticker tk:
    ln sigma_atm = a_tk + b_tk*ln(VIX/100) + c_tk*ln(rv20) + d*x + e*x*ln(VIX/20)
  a, b and c are fitted per ticker. d and e are shared by all tickers.
- rv20: the sample standard deviation (ddof 1) of the last 20 close-to-close log returns of the ticker's own
  daily closes (data/<t>_daily.csv), times sqrt(252). Before the log it is floored at 2%.
- Smile: v1's form on top of the v2 ATM level. That is z = ln(K/F)/(sigma_atm*sqrt(tau/252)) and
  sigma = sigma_atm*(1 + (s1 + s1_term*x)*z + s2*z^2), with s2_put or s2_call by side, flat beyond the turning
  point, and the multiplier clipped to [0.4, 3].
- ATM fit: least squares on ln IV of points with |z| <= 0.5. Each point's IV is first divided by the smile
  multiplier at its model z. Because z depends on sigma_atm, this runs as 4 fixed-point passes. Each pass is OLS,
  then the worst 2% of |residuals| are dropped and OLS runs again. Standard errors are given classical and
  clustered by (ticker, sample date). A ticker needs at least 12 ATM points to get its own fit.
- Smile fit: s1, s1_term, s2_put and s2_call are refitted on OTM points with the v2 ATM level held fixed. This
  uses soft-L1 on the dollar error (scale $0.05) and the same bounds as calibrate.py. The refit is kept only if
  it lowers the leave-one-expiry-year-out price MAE within 2018-2021. If it does not, v1's smile values are kept.
- Prices: the engine's own conventions apply (forward S*exp((R-q)T), r = 4% flat, European Black). This keeps
  v2 price errors comparable with v1_mid.
- Unchanged from v1: the half bid/ask width model, w_on, beta_vix and the VIX estimate.

No-look-ahead rules
- Fit: each point is a 16:00 close. It uses that day's VIX close and rv20 from closes up to and including
  the sample date, all of which are known at that close.
- Engine, v2 mode: for any moment on session d, rv20 comes from closes up to the previous session
  (rv20_prev). Today's move so far is not used. VIX is the usual vix_est (previous VIX close scaled by today's
  move). model_iv in v2 mode raises if neither the date (d=) nor rv20 is given, so it never silently falls
  back to a default. A ticker missing from model_params_v2.json also raises; it never silently falls back to v1.
- The fit sees expiries before 2022-01-01 only. This filter is hard-coded in fit_v2.py and tested with
  poisoned synthetic 2022+ rows. Expiries 2022-01-01 onward are scored once, with --check, by the lead session.

Known limits
- Real closes are last trades (Robinhood daily bars), not quotes. They can be minutes or hours stale against
  the 16:00 spot, and a single print can be off.
- ETF options are American. IV is backed out with European Black-76 on the put-call-parity forward.
  build_points drops ITM points with |z| > 0.5, but early-exercise value can still bias near-ATM puts slightly.
- There is no bid/ask history. The half-width model is fitted on 2026 Robinhood quotes and is [Uncertain] for
  older years.
- Pre-2018 has no real option prices. Before 2018, v2 is a model only and cannot be checked.
- The fit uses rv20 including the sample date. The engine at a 16:00 mark uses rv20 up to the previous session.
  This one-return difference is a deliberate no-look-ahead choice.
- r = 4% flat in pricing, while real rates were about 0% in 2020-21. Price errors include this forward
  mismatch. The IV itself is measured against the parity forward.
- Data at the first fit (2026-12-14): 276 usable pre-2022 points, from only two expiry years (2018, 2021).
  QQQ has 15 ATM points. With two years, leave-one-year-out trains on a single year, and v2 extrapolated badly
  (out-of-fold price MAE worse than v1). The parameters from that run are not committed. Rerun fit_v2.py when
  the harvest covers 2018-2021 before any --check.
