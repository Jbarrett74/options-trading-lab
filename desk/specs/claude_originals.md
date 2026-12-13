# Claude originals: pre-registered hypotheses (written 2026-12-13, before any test)

Family: originals. Scripts: desk/lab/strategies/originals/. Results: desk/results/originals.md and originals_registry.csv.
Account fit: SPY/QQQ/IWM, defined risk, max loss <= $60 per trade including fees ($0.04 per contract per leg each way), $200 total. (CLAUDE.md still says $45/$160; the playbook and desk README say $60/$200 as of 2026-12-13. This family uses $60 as briefed.)

## Why these ideas (the friction problem)
docs/findings.md: on 1-wide SPY spreads the bid/ask cost $9 to $17 per trade, which was most of the loss. In the calibrated engine (desk/lab/engine.py) the half bid/ask of a leg grows with the leg's price (h1*mid + h2*mid*|z|). Checked on prices only, before any outcome: a 1-wide ATM SPY call spread 5 sessions out costs 0.06-0.16 over mid to open; the same shape on IWM costs 0.04-0.07; shorter expiries cost less. So friction falls with (a) paying it once (hold to expiry, settle at intrinsic, no exit fee), (b) cheaper legs (IWM, OTM legs, fewer days), (c) fewer trades with a bigger expected move per trade, (d) not crossing the spread at all (limit at mid, if it fills honestly).

## Common rules (all hypotheses)
- Signal from data up to the close of day t. Entry on session t+1: SPY at 10:07 ET (engine intraday price; matches the live run time), QQQ and IWM at the daily open (engine is daily-only for them). No same-bar look-ahead.
- Prices: desk/lab/engine.py (calibrated surface, VIX estimate without look-ahead). Conservative fills: buy at modeled ask, sell at modeled bid, $0.04 per leg each way. Cost x1.0 and x1.5. Settlement at intrinsic on the expiry close, no exit fee.
- Strikes on a $1 grid. Expiry = first listed expiry (engine.expiry_listed) at least H sessions after entry; skip if none within H+5 sessions. Before 2010-06 only monthlies exist, so many early dates are skipped.
- Cap-fit: if the modeled conservative max loss (engine max_loss, fees both ways) is above $60, step both strikes $1 further out of the money (debit) or toward the money (credit), up to 10 steps; skip if still above $60.
- One position at a time per variant: no new entry while the variant's previous trade is open. So the t-stat uses n with overlap 1.
- Exits checked at daily closes only (for SPY too), using the engine's close-of-day marks.
- Periods (PREREG): design 2005-2017, validation 2018-2022, holdout 2023+ (to 2026-04-09 for SPY intraday, 2026-12-11 daily).
- Baselines: directional hypotheses are compared with a random-direction spread (coin flip, bull or mirror bear, same days, same rules). H3 is compared with the same structure on every eligible week with no gate.

## H1. Oversold bounce, bull call debit spread (OTM legs), hold to expiry
- Signal at close t (own ticker): close-to-close return <= -1.0%, -1.5% or -2.0%; or VIX close >= 1.20 x mean of the prior 10 VIX closes. Each with and without "close above its 200-day average". 8 signal variants.
- Structure: long call at the first strike at or above entry spot, short call W higher, W = 1 or 2, cap-fit. Horizon H = 2 or 4 sessions.
- Exit: (a) hold to expiry; (b) take profit at a daily close when the conservative close value is at least 2x the debit (the user's standing rule), else hold.
- Reason: short-term mean reversion after sharp drops is a documented SPY effect; few entries with a bigger expected move, OTM call legs are cheap after selloffs (skew), and holding to expiry pays the spread once.

## H2. Opex week, bull call debit spread to the monthly expiry
- Signal: calendar only. Entry on the first session of the week that holds the monthly third-Friday expiry; expiry = that monthly (listed in every year since 2005).
- Structure as H1 (W = 1 or 2, cap-fit, OTM call legs), hold to expiry.
- Reason: a documented positive drift into monthly expiry; the date is known in advance and monthlies cover the whole design period.

## H3. Short iron butterfly only when VIX is far above realized vol, hold to expiry
- Signal at close t: VIX / RV20 >= 1.15, 1.30 or 1.50, where RV20 = annualised stdev of the last 20 SPY daily log returns x 100. Also an ungated version (every week). Entry on the first session of each calendar week only, if the prior close passes. H = 4 sessions.
- Structure: short call and short put at the strike nearest entry spot, long call +W and long put -W, W = the largest integer 1-8 whose conservative max loss is <= $60; skip if W < 2.
- Reason: the variance risk premium is the most persistent option premium; an iron butterfly is the one short-vol shape whose large credit fits a $60 max loss, and holding to expiry pays four legs' spread once.

## H4. Limit order at the mid on entry (SPY only)
- Applied to the SPY versions of the H1, H2, H3 finalists. At 10:07, limit at the modeled spread mid (rounded one cent in our favour). Fill rule: at each 1-minute bar close from 10:08 to 10:37 (5-minute bars after 2026-04-09), recompute the modeled mid with that bar's spot and VIX estimate; filled at the limit only if the modeled mid trades through it by at least $0.02 (debit: mid <= limit - 0.02; credit: credit at mid >= limit credit + 0.02). Not filled: no trade (no chase). Exit: hold to expiry. Secondary (also pre-registered): unfilled orders chase at the conservative price at 10:37.
- Reason: removes the entry half-spread; requiring a trade-through models adverse selection honestly (fills come when price moves against the position).

## H5. After a drop or VIX spike, sell a bull put credit spread (OTM puts), hold to expiry
- Signal: same 8 variants as H1.
- Structure: short put at the first strike at or below entry spot, long put W lower, W = 1 or 2; cap-fit moves strikes up (toward the money) until max loss <= $60. Horizon as chosen for H1.
- Reason: same bullish view as H1 but sold through puts, which carry the skew premium right after selloffs; wins if the market merely does not fall further.

## Signal stage (design 2005-2017 only)
- H1/H5: forward return from the entry price to the close H sessions later, and the share finishing up; compared with all days. Up to 2 signal variants with the highest design t-stat (one at a time sampling) go on, with the better H.
- H2: Monday-to-opex-Friday return vs all other Monday-to-Friday weeks.
- H3: realized |move| to expiry divided by the model's implied 1-sd move, gated vs ungated.

## Option stage and finalists
- Option variants: H1 2 signals x 3 tickers x W 2 x exit 2 = 24; H5 2 x 3 x 2 = 12; H2 3 x 2 = 6; H3 4 x 3 = 12; H4 on finalists. More than 20 variants, so the t bar is 3.0 (PREREG 4).
- Finalist rule (design only): n >= 60, mean > 0 at cost x1.0 and x1.5, mean above its baseline; top 4 by design t-stat, at most 2 per hypothesis. If none qualify, the top 2 by design mean go to validation as informational finalists, marked fail in advance.
- Validation once per finalist; holdout once, only if validation mean > 0 at x1.0 and x1.5.
- Also reported: random baseline, 1,000-path bootstrap of out-of-sample trades from $1,000 at one contract (share of paths that can no longer fund a $60 trade, median ending equity), worst drawdown (PREREG 6), and a robustness reprice with Black-Scholes on RV20 x 1.0/1.2/1.4 with half-spread max($0.02, 5% of mid) per leg.

## Not tested, and why
- Friday-to-Monday: Monday expiries only from 2018-08, so the design period cannot test it.
- 0DTE structures: daily expiries only from 2022-11, and the engine misprices 0DTE (ATM +$0.36, far wings too low).
