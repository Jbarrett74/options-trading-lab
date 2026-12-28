# Pulling a chain snapshot from Robinhood for gamma_check.py

**Since 2026-12-16 the daily map is SPY only (FORWARD_TEST.md, change of 12/15). Skip every QQQ and IWM step and row below. That leaves about 7 Robinhood calls.**

Read-only. Every call below only reads data. Never call an order, cancel, alert or watchlist tool from this procedure.

Budget for a normal weekday run: 1 ToolSearch + 13 Robinhood calls (SPY 6, QQQ 4, IWM 2, spot 1). Writing files and running the two scripts are extra Bash calls (about 4).

Tested in the dry run on Sunday 2026-12-13 (quotes were Friday 12/11 close, 21:14-21:15 UTC). Anything marked "untested" was not tried that day.

## 0. Before pulling

- Skip weekends and market holidays in one line (playbook 4.4). Option bid/ask and greeks before 9:30 ET are the prior close. Open interest is always the prior day's (same-day 0DTE opens are invisible).
- Load the schemas first. The Robinhood server rejects calls made from memory:
  `ToolSearch("select:mcp__Robinhood_Trading__get_option_instruments,mcp__Robinhood_Trading__get_option_quotes,mcp__Robinhood_Trading__get_equity_quotes")`
- Make a private scratch folder for the run, e.g. `<scratchpad>/gamma_<date>/`.

## 1. Spot (1 call, all three tickers)

`mcp__Robinhood_Trading__get_equity_quotes(symbols=["SPY","QQQ","IWM"])`

- During the session use `quote.last_trade_price` and check `venue_last_trade_time` is recent.
- Dry run: SPY `last_trade_price` 705.37 at 2026-12-11T20:59:59Z (the 4:00pm ET print). The `close` field on Sunday still showed 12/10 (703.50), so the official 12/11 close was not found through this tool. Do not use `last_non_reg_trade_price` (after-hours, 708.15 that night).

## 2. Contract ids: get_option_instruments

Parameters (exact names): `chain_symbol`, `expiration_dates` (comma-separated YYYY-MM-DD), `type` ('call'/'put', optional), `strike_price` (one exact strike, e.g. "700.0000"), `cursor`, `state`, `tradability`, `ids`, `chain_id`.

What the dry run showed:
- 100 contracts per page, sorted by strike ascending; inside one strike the expiries and types come in no fixed order.
- Leaving `type` out returns calls and puts together. With 5 expiries there are 10 contracts per strike, so one page = 10 strikes.
- `next` is base64 text: `p=<last strike>` (for example `cD03MDkuMDAwMA==` = `p=709.0000`), or `o=<offset>&p=<strike>` when a page ends inside a strike. Pass it back verbatim.
- Jumping to the first strike you want: a hand-made cursor `base64("p=<K_lo minus 1>.0000")` returned the page starting at K_lo (`cD02ODkuMDAwMA==` = `p=689.0000` gave 690 first). This is not documented by the tool. If it is ever refused, fall back to `strike_price` calls (one strike per call, every listed expiry comes back) or to verbatim paging from the lowest strike (about 6 wasted pages for SPY).
- `strike_price` with 9 expiries returned 18 contracts in one call. Useful for single missing strikes, too slow for a range.

Scope per ticker (fixed, so maps are comparable day to day):

| Ticker | Expiries | Strikes ($1 grid) | Contracts | Instrument pages | Quote calls |
|---|---|---|---|---|---|
| SPY | next 5 listed expiries, today included | floor(spot x 0.98) to ceil(spot x 1.02) | about 300 | 3 | 3 |
| QQQ | next 3 listed expiries | floor(spot x 0.985) to ceil(spot x 1.015) | about 126 | 2 | 2 |
| IWM | next 3 listed expiries | floor(spot x 0.985) to ceil(spot x 1.015) | about 54 | 1 | 1 |

QQQ and IWM scopes are untested; their expiry calendars were not checked in the dry run. If a page shows fewer contracts per strike than 2 x expiries, an expiry is not listed; note it and carry on.

SPY call, page 1 (spot 705.37 on 12/11 gives K_lo 691; the dry run started at 690):

```
mcp__Robinhood_Trading__get_option_instruments(
    chain_symbol="SPY",
    expiration_dates="2026-12-14,2026-12-15,2026-12-16,2026-12-17,2026-12-18",
    cursor="cD02ODkuMDAwMA==")          # base64("p=689.0000")
```
Pages 2 and 3: same call with `cursor` = the previous reply's `next`. Stop after the page that reaches K_hi.

Right after each page, write one line per contract to `<scratch>/SPY_ids_p<N>.txt`:
`<id>,<expiration_date>,call|put,<strike>` (for example `9903bc33-cdb0-4449-8d88-495b6d65b9e7,2026-12-14,call,700`). Drop strikes above K_hi. Instrument replies (about 35 KB per page) come back inline, so this has to be copied from the reply. Check the line count and that no id repeats.

## 3. Quotes: get_option_quotes

`mcp__Robinhood_Trading__get_option_quotes(instrument_ids=[<up to 100 ids>])`

- 100 ids per call worked three times in a row. Each result has `bid_price`, `ask_price`, `implied_volatility`, `gamma`, `open_interest`, `updated_at`. Above 20 ids the official `closes` are left out (`closes_error`); not needed here.
- A 100-id reply (about 72 KB) is too large to show inline, so the harness saves it to a file and prints the path. Copy that file to `<scratch>/SPY_q<N>.json`. No hand copying.
- A short reply (38 ids, about 27 KB) came back inline and had to be copied by hand into a CSV: `id,bid,ask,iv,gamma,open_interest[,updated_at]`. To avoid that, send full batches of 100. Padding the last batch with repeated ids from an earlier batch should force a saved file (build_snapshot.py ignores duplicates), but repeated ids were untested.
- Every id sent must come back. build_snapshot.py refuses to write a snapshot if any id lacks a quote.

## 4. Build the snapshot and run the check

```
python3 desk/lab/gamma/build_snapshot.py \
    --ids <scratch>/SPY_ids_p*.txt --quotes <scratch>/SPY_q*.json \
    --out desk/lab/gamma/snapshots/SPY_<YYYY-MM-DD>_<HHMM>ET.csv
python3 desk/lab/gamma/gamma_check.py \
    --chain desk/lab/gamma/snapshots/SPY_<YYYY-MM-DD>_<HHMM>ET.csv \
    --spot <spot> --ticker SPY --log desk/lab/gamma/log.csv --event map_am
```
Repeat for QQQ and IWM. gamma_check prints one JSON line. With `--log` it also appends the `map_am` row defined in FORWARD_TEST.md. Commit the snapshot CSVs and log.csv with the run's other files.

Blank gamma (Robinhood leaves it out on some deep in-the-money contracts: 2 of 438 in the dry run) is filled by gamma_check from a neighbouring strike's IV and counted in `n_gamma_filled`.

## 5. Dry run, 2026-12-13 (Friday 12/11 close data)

- Calls used: 1 equity quote, 3 instrument pages (5 expiries, 690-719) + 11 `strike_price` calls (680, 685, 720, 725, 730 on all 9 expiries 12/14-12/24; 690-715 by $5 on 12/21-12/24), 5 quote calls. 438 contracts, all quoted. The extra 11 calls were only to cover the requested 680-730, 12/14-12/24 range. A daily run does not make them.
- Snapshot: `snapshots/SPY_2026-12-11_close.csv`. Mixed grid: $1 strikes 690-719 for 12/14-12/18, $5 strikes elsewhere. The mixed grid biases the per-strike flip and the net-exposure walls toward the $5 strikes, which carry more expiries.
- The daily scope alone (300 contracts) gave net GEX -$3.02B per 1% against -$3.78B for all 438 (80%). It gave the same regime (negative), the same scenario flip result (none within +/-5%) and the same put wall (700). The net call wall moved from 725 to 719. Both are tiny positives on a book where nearly every strike is net negative, so treat the call wall as unstable.
