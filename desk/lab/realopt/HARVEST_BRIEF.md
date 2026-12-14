# Harvest brief: real expired-option prices for engine v2 (2026-12-14)

Goal: collect real Robinhood daily closes for a fixed grid of expired SPY, QQQ and IWM monthly options, 2018-2026. Engine v2 will back implied vol out of these prices and replace the VIX-based guess that made IWM look cheap.

Hard rules
- Read-only toward the broker. NEVER place, cancel or change any order. Never change scheduled tasks.
- Never invent a number or an id. If a lookup fails, write NOT_FOUND or the error text.
- No account numbers, names, emails or keys in any file.
- Write only your own two files (below). Do not edit anything else. Do not commit; the lead session commits.

Your slice: plans/<TICKER>_<PERIOD>.csv (columns ticker,expiry,set,type,m_anchor,strike,anchor_close,sample_date,td_before,spot). One row = one contract on one sample date.

Tools (load schemas first with ToolSearch "select:mcp__Robinhood_Trading__get_option_instruments,mcp__Robinhood_Trading__get_option_historicals")

Step 1, ids. For each unique (expiry, type, strike) in your plan:
  get_option_instruments(chain_symbol=<TICKER>, state="expired", expiration_dates=<expiry>, type=<type>, strike_price="<strike>.0000")
  - Do NOT call it without strike_price: a whole expiry is about 100 rows a page and wastes context.
  - If empty: try strike+1 and strike-1 once each, then the nearest multiple of 5 (and 2.5 for IWM/QQQ in 2018-2019 if needed). Record the strike actually found.
  - If the expiry itself returns nothing for an ATM strike, try the trading day before (holiday) once, then record NOT_FOUND for that expiry.
  Append to raw/<TICKER>_<PERIOD>_ids.csv with header: expiry,type,plan_strike,strike,id,note

Step 2, prices. Group the plan rows by sample_date. For each date, take the ids that need that date (up to 10 per call):
  get_option_historicals(instrument_ids=[...], start_time=<date>, end_time=<date>, interval="day")
  This returns one daily bar per id. Ids from different expiries can share one call.
  Append to raw/<TICKER>_<PERIOD>_bars.csv with header: id,expiry,type,strike,sample_date,close,high,low,interpolated
  - interpolated = 1 if the bar has "interpolated": true, else 0. Keep those rows; the builder drops them.
  - If an id has no bar, write the row with close empty and interpolated = NA.

Working method
- Write to the CSVs as you go, at least every 10 calls, with a short Bash heredoc append. Copy ids exactly; read back a few lines after each append to check that no UUID is cut.
- Before each call, skip anything already in your CSVs, so you can resume after an interruption.
- Do not paste tool output into your reasoning beyond what you need. Keep notes short.
- If you hit rate limiting (429 or similar), wait by doing your CSV checks, then retry. Report it.
- If you run low on budget, stop cleanly with the CSVs consistent, and report how far you got.

Report back in under 15 lines:
- ids found / not found (count), and which expiries failed
- bar rows written, how many interpolated, how many empty
- three spot checks: for three ATM rows, close vs spot and whether the price looks sane (an ATM 1-day option on SPY should be a few tenths to about $2)
- anything odd (strike increments, missing months, rate limits)

Scope cut (2026-12-14, after the first usage-limit stop)
- Priority 1: fetch bars (Step 2) for every id you have already found, before any new id lookup.
- Priority 2: new id lookups only for expiries in odd months (Jan, Mar, May, Jul, Sep, Nov). Skip even-month expiries you have not started.
- Use one call per (expiry, type) group only if it is cheaper; otherwise keep per-strike lookups.
