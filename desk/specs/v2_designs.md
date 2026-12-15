# Engine v2: pre-registered strategy designs (written 2026-12-14, before any v2 data is analysed)

Family: v2designs. Nothing in this file may change after any v2 result is seen; changes go under "Amendments" with a reason.
Not opened while writing this: desk/lab/realopt/raw/ and desk/lab/realopt/iv_points.csv. No broker calls were made.
Read first: desk/PREREG.md (all amendments), desk/RULEBOOK.md, desk/specs/INDEX.md, desk/results/{saty,credit0dte,regime,originals}.md, paper_trading/real_rules.md.

Totals: 2 hypotheses kept, 16 variants (12 in H1 including 4 ungated baselines, 4 in H2). Under 20, so the t bar is 2.0 (PREREG item 4). Ten other ideas are rejected in writing at the end, most on cost.

## 1. What already failed, and the design rules that follow

| Evidence | Source | Design rule taken from it |
|---|---|---|
| Saty debit spreads: about zero at mid (-$1.72 to +$0.18), -$3.40 to -$6.09 at conservative fills; same-day round trip cost about $4-5 | desk/results/saty.md | No same-day round trips. Pay the bid/ask once: hold to expiry. |
| 0DTE $1 put credit: no strike distance both pays 0.41 and is priced above its historical loss | desk/results/credit0dte.md | No 0DTE; v2 has no intraday prices anyway. |
| 5-session ATM 1-wide SPY debit spreads, ungated: put -$6.39 (t -5.6), call -$9.59 (t -7.8); no gate fixes them | desk/results/regime.md | Unconditional "drift" in a 1-wide digital does not pay the cost. A design needs a specific reason the probability is mispriced. |
| Iron butterfly 4 sessions, VIX/RV gate: SPY -$7.06 ungated, -$2.26 to -$3.89 gated | desk/results/originals_registry.csv (H3 rows) | Four legs are expensive; only try it where legs are cheapest (close to expiry, IWM) and the vol gate uses the ticker's own IV. |
| Limit at mid: fills 56-70%, adversely selected | desk/results/originals.md (H4) | Every design here assumes conservative fills. No mid-fill assumptions. |
| IWM dip bull call: engine +$20.52, real prints +$5.04 (t 0.40) | desk/results/originals.md (gate 9) | Gate 9 on real bars is the real test. Designs here use daily closes and monthly or Friday expiries so they can be repriced on real bars. |
| v1 signal stage: realized 4-day move / model implied sd = SPY 0.736, QQQ 0.642, IWM 1.128 (fair 0.798) | desk/results/originals_registry.csv (signal H3 rows) | v1 overpriced SPY and QQQ vol and underpriced IWM vol. A vol-premium test only means something on v2's ticker-specific IV. |

PREREG engine v2 amendment (desk/PREREG.md): real expired monthly closes 2018-01 to 2026-11 only, at 30, 15, 5 and 1 sessions before expiry. No real intraday prices. Before 2018, v2 is still a model. So every rule here uses daily closes only, and entries are at a close.

## 2. Cost model used for every budget

- Engine: desk/lab/engine.py price_spread with half_width and desk/lab/data/model_params.json (fitted 2026-12-13). Spots: 2026-12-11 closes in desk/lab/data/{spy,qqq,iwm}_daily.csv (SPY 705.29, QQQ 640.57, IWM 263.25). VIX given as an input (12-35). Entries at the 16:00 close. Scripts used, not committed: /tmp/claude-0/s/291173301657/scratchpad/costs.py and costs2.py.
- "Entry cost" = (conservative entry minus mid) x 100 per spread. "Exit cost" = (mid minus conservative exit) x 100. Fees $0.04 per contract per leg each way. A position held to expiry settles at intrinsic and pays no exit cost and no exit fee. Max loss is checked with fees both ways, as engine.simulate_spread does.
- Model vs real half-widths. I computed these from desk/lab/data/calib_quotes.csv: OTM quotes within 2% of spot, median half-width, real vs model.

| Ticker | DTE 0 | 1-2 | 3-7 | 8-14 | 15-30 | 31-45 |
|---|---|---|---|---|---|---|
| SPY real / model | 0.005 / 0.006 | 0.010 / 0.021 | 0.020 / 0.038 | 0.045 / 0.055 | 0.045 / 0.086 | 0.080 / 0.122 |
| IWM real / model | 0.005 / 0.007 | 0.010 / 0.012 | 0.020 / 0.018 | 0.013 / 0.020 (n 2) | 0.037 / 0.037 | not found |
| QQQ real / model | 0.010 / 0.027 | 0.045 / 0.043 | 0.080 / 0.061 | not found | 0.110 / 0.112 | not found |

So the engine fits IWM and QQQ well. For SPY it is about 2x too wide past 1 DTE. The budgets below use the engine, as PREREG requires. Where SPY's real cost is likely lower, that is said and marked [Uncertain]. All of these quotes are from Nov-Dec 2026. Older years were probably wider (desk/lab/calibration.md section 5.5).

## H1. Short-dated short iron butterfly on monthly expiries, sold only when the ticker's own v2 IV is high against its realized vol

Who pays you, and why it could work after costs
- Buyers of short-dated ATM options (hedgers and gamma buyers) pay a variance premium. On v1 prices, SPY's realized 4-day moves were 0.736 of the model's implied sd against 0.798 fair (desk/results/originals_registry.csv). This design sells that premium only when v2's ticker-specific implied vol is high against the ticker's own trailing realized vol.
- One-day index returns are more peaked near zero than a normal distribution [Uncertain; not measured in this repo]. A narrow short iron fly collects exactly that.
- The structure is the one short-vol shape that fits $60 (desk/specs/claude_originals.md H3 reasoning). It is held to expiry, so the bid/ask is paid once. All four legs are at or out of the money, so their half-widths are the smallest available. QQQ is excluded (see the cost table).

Strongest reason it will fail
- The same shape at 4 sessions lost on SPY at every VIX/RV gate (-$2.26 to -$7.06, desk/results/originals_registry.csv). At a $60 cap the wings are 1-4 points against a 1-day SPY standard deviation several times larger, so the trade is really a pin bet: about $3-4 of modeled vol edge [Uncertain, rough normal approximation] against about $6-10 of cost.
- Before 2018 the gate is a model output. The v2 ATM level uses only VIX and RV20 (PREREG v2 amendment), so in design "v2 IV / RV20" is just a function of VIX and RV20.

Exact rules
- Tickers: SPY, IWM.
- Expiries: standard monthly only (third Friday, or the trading day before if Friday is closed). Listed every year since 2005 (engine.expiry_listed), and the same set the v2 harvest uses.
- Entry: at the close of the session h sessions before expiry, with h = 1 (T-1) or h = 5 (T-5). These are the harvest sample dates (desk/lab/realopt/make_plan.py).
- Price scale: each trade is run on the ticker's path multiplied by (2026-12-11 close / entry close), with $1 strikes. This is the credit0dte A5s method (desk/results/credit0dte.md Amendment 1), so the bet has today's shape in every year. The nominal-price run is reported as a sensitivity only and is never used for selection.
- Strikes: body K = integer strike nearest the entry close. Sell K put and K call, buy K-W put and K+W call. W = the largest integer from 1 to 8 whose conservative max loss (W minus conservative credit, x100, plus $0.32 fees) is at most $60 at cost x1.0. Skip the month if no W fits.
- Gate (data known at the entry close only): r = v2 ATM implied vol for the trade's tenor at entry / RV20. RV20 = annualised stdev of the last 20 daily log returns of the same ticker, ending at the entry close.
  - Thresholds are the 33rd and 50th percentiles of r over that ticker's eligible design-period entry dates (2005-2017). They are computed from inputs only, before any P&L is seen, and frozen in a file next to the scripts.
  - A trade happens when r is at or above the threshold. Higher thresholds are not allowed: they would leave fewer than 100 trades (gate 2) on monthly entries.
- Exit: hold to expiry and settle at the official close in the daily file. No take profit, no stop, no early close. Stops and early exits made things worse before (docs/findings.md section 3), and closing pays a second bid/ask.
- Events: no filter. The calendar starts in 2022 (desk/PREREG.md, Data), so design cannot test one. FOMC/CPI/jobs inside the window is logged per trade, for information only.
- Data needed: daily closes of SPY or IWM and VIX (back to 2005). The v2 surface is needed for pricing and the gate. Real expired-option closes are needed for gate 9 (2018+).

Variants (12)
| id | ticker | h | gate | role |
|---|---|---|---|---|
| H1-S1-0 | SPY | 1 | none | baseline (counted as a variant, not a candidate) |
| H1-S1-33 | SPY | 1 | r >= p33 | candidate |
| H1-S1-50 | SPY | 1 | r >= p50 | candidate |
| H1-S5-0 | SPY | 5 | none | baseline |
| H1-S5-33 | SPY | 5 | r >= p33 | candidate |
| H1-S5-50 | SPY | 5 | r >= p50 | candidate |
| H1-I1-0 / -33 / -50 | IWM | 1 | none / p33 / p50 | baseline / candidate / candidate |
| H1-I5-0 / -33 / -50 | IWM | 5 | none / p33 / p50 | baseline / candidate / candidate |

Expected n: about 216 monthly expiries 2005-2022, design plus validation, for the ungated rows; about 144 at p33 and about 108 at p50, before months that fail the cap are skipped.

Cost budget (engine, conservative entry, held to expiry; minimum gross edge = entry cost + $0.16 opening fees)
| Ticker, h | VIX 12 | VIX 15 | VIX 20 | VIX 25 | VIX 35 |
|---|---|---|---|---|---|
| SPY T-1: W, entry cost | 2, $5.89 | 2, $6.47 | 3, $10.39 | 3, $13.46 | 4, $22.15 |
| IWM T-1: W, entry cost | 1, $5.61 | 1, $5.74 | 2, $7.27 | 2, $9.22 | 2, $12.03 |
| SPY T-5: W, entry cost | 3, $12.35 | 3, $15.08 | 4, $19.67 | 4, $26.50 | 4, $38.16 |
| IWM T-5: W, entry cost | 2, $6.39 | 2, $8.96 | 2, $10.47 | 3, $12.10 | 3, $18.05 |
| QQQ T-1 (excluded) | 2, $13.03 | 2, $14.43 | 3, $17.31 | 3, $22.23 | 4, $31.21 |

Minimum gross edge per trade at VIX 20: SPY T-1 $10.55, IWM T-1 $7.43, SPY T-5 $19.83, IWM T-5 $10.63. At cost x1.5 (PREREG 5) these become about 1.5x. Mid credits at VIX 20 (engine): SPY T-1 W3 2.554, IWM T-1 W2 1.503, SPY T-5 W4 3.617, IWM T-5 W2 1.755. Real SPY widths are about half the model's at 1-7 DTE (table in section 2), so SPY's real budget may be about half [Uncertain].
Plausibility: T-1 is the only horizon where the budget is under $11 at normal VIX. SPY T-5 needs about $20 of edge per trade on a $60 risk, and I expect it to fail. It stays in only because the T-5 harvest grid makes gate 9 cheap to check, and so the horizon question gets a direct answer.

Signal stage (model-free, design 2005-2017 only, before any option P&L)
For each eligible entry: the realized E[min(|S_T - K|, W)], using the same W, against the v2 mid credit. Report the ratio realized / v2-implied, gated against ungated. If the mean of (v2 mid credit minus realized payout) x 100 is below the entry cost on every candidate, the hypothesis stops here and is logged as failed.

Gates it must pass (PREREG 1-9)
1. Max loss at most $60 by construction (W cap-fit), checked per trade.
2. At least 100 trades in design plus validation (p33 and p50 sized for this).
3. Positive mean in design, validation and holdout at conservative fills.
4. t >= 2.0 on design plus validation. Overlap is 1: one trade per month.
5. Positive at cost x1.5.
6. Bankroll: $1,000 start, one fly, worst drawdown under $400.
7. 20 paper trades with the gamma gate logged. At one monthly trade per ticker this takes about 10 months with both tickers. Stated now so it is not a surprise.
8. Random days: the gated mean minus the mean of 1,000 random same-size subsets of the ungated pool (same ticker, same h) must be at least 2 standard deviations of that random distribution. Ungated baselines cannot pass gate 8; they are reported only.
9. Real bars: reprice every 2018+ finalist trade on Robinhood expired daily closes for the exact four strikes. These are separate lookups: the harvest grid's 0/1/2% strikes do not match K plus or minus W. Costs on prints: the engine's fitted half-width, and a harsh max($0.02, 5% of price) per leg, as in desk/results/originals.md. Must stay positive at the fitted cost. Four last-trade prints at unknown times make a noisy fly price [Uncertain]; any 2018+ leg with no bar makes that trade "not found", not zero.
- Also checked once, after the surface fit: in 2018+ the gate is recomputed on real harvested T-1/T-5 IV, and a finalist must keep a positive mean with that gate.

## H2. Turn of the month: 1-wide bull call spread (OTM legs) held to the first Friday expiry after the window

Who pays you, and why it could work after costs
- Month-end and month-start flows (pension and fund rebalancing, salary inflows) are a published reason why index returns cluster from the last trading day to the third day of the new month [Uncertain: from published research, not measured in this repo].
- If that drift exists, an at-the-money 1-wide call spread is a digital bet whose risk-neutral price ignores it. The edge per trade is about $100 x (real probability of finishing above the strikes minus the spread's price).
- Paid once: 2 legs, both out of the money, held to expiry. Traded 12 times a year.

Strongest reason it will fail
- The regime study's ungated 5-session ATM call debit lost $9.59 per trade on SPY (desk/results/regime.md). The calendar effect must add about 8 probability points on SPY to cover the cost. If the effect is real it is widely known, and probably arbitraged smaller since 2010.
- Before 2010-06 there are no weekly expiries (engine.expiry_listed), so design covers 2010-06 to 2017 only.
- IWM's Friday weekly listing history is approximate. The engine's IWM calendar was wrong for Mon/Wed in 2020-21 (desk/results/originals.md, Data problems).

Exact rules
- Tickers: SPY, IWM.
- Signal: calendar only. Day -1 = the last session of a month; days +1, +2, +3 = the first three sessions of the next month. Nothing else.
- Entry: at the close of day -2 (the second-to-last session of the month).
- Expiry: the first Friday expiry (or holiday-shifted Thursday) on or after day +3 that engine.expiry_listed accepts. Skip the month if it is more than 8 sessions after entry.
- Price scale: as in H1 (path multiplied by 2026-12-11 close / entry close, $1 strikes). The nominal run is a sensitivity only.
- Strikes: long call at the first integer strike above the entry close, short call $1 higher. If the conservative max loss (debit x100 + $0.16) is above $60, move both strikes up $1, up to 10 steps; skip if it still does not fit.
- Exit: variant (a) hold to expiry and settle at intrinsic. Variant (b) close at the conservative bid at the close of day +3, unless day +3 is the expiry. (b) pays a second bid/ask; it is there to measure the window itself.
- No take profit, no stop. Events: none filtered; the first-Friday jobs report often falls in the window and is logged.
- Data needed: daily closes only (SPY, IWM, VIX), 2010-06 onward for design. v2 surface for pricing. Real expired weekly closes 2018+ for gate 9, from separate lookups, because the harvest has monthlies only.

Variants (4)
| id | ticker | exit |
|---|---|---|
| H2-S-a | SPY | hold to expiry |
| H2-S-b | SPY | close at day +3 |
| H2-I-a | IWM | hold to expiry |
| H2-I-b | IWM | close at day +3 |
Expected n: about 91 months in design (2010-06 to 2017-12) plus 60 in validation, about 151 per variant, before cap skips.

Cost budget (engine, VIX 20, cap-fit strikes; "exit" priced with spot unchanged 3 sessions later)
| Variant | Spread, expiry (from a 12/11 entry) | Debit cons / mid | Entry cost | Exit cost | Fees | Minimum gross edge per trade |
|---|---|---|---|---|---|---|
| SPY hold, 5 sessions | 709/710, 12/18 | 0.56 / 0.477 | $8.27 | 0 | $0.08 | $8.35 |
| SPY hold, 8 sessions | 710/711, 12/23 | 0.59 / 0.487 | $10.26 | 0 | $0.08 | $10.34 |
| SPY day +3 exit | 709/710, 12/18 | | $8.27 | $5.42 | $0.16 | $13.85 |
| IWM hold, 5 sessions | 264/265, 12/18 | 0.56 / 0.505 | $5.46 | 0 | $0.08 | $5.54 |
| IWM hold, 8 sessions | 264/265, 12/23 | 0.59 / 0.535 | $5.54 | 0 | $0.08 | $5.62 |
| IWM day +3 exit | 264/265, 12/18 | | $5.46 | $3.66 | $0.16 | $9.28 |
At VIX 15 the SPY hold entry cost is $6.39-7.09, IWM $4.06-4.92. At VIX 25: SPY $10.94-12.66, IWM $5.52-6.21 (engine runs above).
In probability terms: IWM hold needs the real chance of finishing above the strikes to beat the spread's price by about 5.5 points; SPY by about 8-10 points at engine costs, or about half that at real SPY widths [Uncertain]. The (b) variants need 9-14 points and are not expected to pass.

Signal stage (model-free, design 2010-06 to 2017-12 only)
- The share of windows where the expiry close is above the long strike plus $0.50, against the v2 mid of the spread. Compare with the same statistic on every other entry day with the same horizon rule (random days).
- If the window does not beat random days by more than the entry cost per trade on either ticker, stop here and log as failed.

Gates it must pass
- 1 to 6 as for H1. Overlap is 1: one trade a month, so trades do not overlap.
- 7: 20 paper trades, about 10 months with both tickers.
- 8: two baselines, both required at t >= 2 on design plus validation:
  - random days: the same spread and horizon entered on 1,000 random non-window closes of equal count;
  - random direction: a coin flip between this spread and its mirror bear put spread (1 wide, OTM puts, cap-fit) on the same days.
- 9: reprice 2018+ trades on real expired weekly daily closes (fitted and harsh costs, as H1). Must stay positive at the fitted cost.

## 3. Common procedure for both hypotheses

- Periods: design 2005-2017 (H2 effectively 2010-06 to 2017), validation 2018-2022 once, holdout 2023+ once, only for finalists that pass validation (PREREG).
- Order of work:
  1. Finish the v2 fit and its 2022-2026 error check (PREREG v2 amendment).
  2. Freeze the H1 gate thresholds from inputs.
  3. Signal stage on design.
  4. Option stage on design.
  5. Pick finalists.
  6. Validation.
  7. Holdout.
  8. Gates 8 and 9.
  Each stage's file is committed before the next stage starts.
- Finalist rule (design data only): design n >= 50 and expected design-plus-validation n >= 100; mean > 0 at cost x1.0 and x1.5; mean above its gate-8 baseline. Pick the top 4 by design t, at most 2 per hypothesis. Ungated H1 rows are never finalists.
- Every variant and baseline goes into desk/registry.csv (PREREG bookkeeping), including the signal-stage stops.
- Cost x1.5 and the nominal-price run are sensitivities, not variants.
- No variants may be added after results. A new idea is a new family with its own pre-registration, and the variant count of this family stays 16.

## 4. Rejected ideas (cost budget cannot plausibly be met, or the data cannot test it)

| Idea | Why rejected (numbers from the engine runs in section 2 unless a path is given) |
|---|---|
| 30-45 DTE 1-wide verticals (bull put at the money, bull call with OTM legs, put 1% out), any ticker | Does not fit $60 at conservative fills. At VIX 20, 35 calendar days: SPY 705/704 put credit max loss $83.16 with $18.78 entry cost; QQQ 641/640 $87.16 and $24.42; IWM 263/262 $74.16 and $8.64. At 42 days, SPY 706/707 call debit max loss $85.16 and $22.84 entry cost. A $60 version needs the short strike well in the money and still pays $9-27 to enter, which is 9-27 probability points of edge on a $1 digital. Real SPY 31-45 DTE half-width is 0.080 against the model's 0.122 (section 2): still about $16 a round trip. A month's index drift cannot plausibly cover that. |
| Selling vol at 30-45 DTE (credit spreads, condors, iron flies) | At a $60 cap the only short-vol shape is a fly with wings of a few points. At 30+ DTE that is a pin lottery, not a vol sale. Also 4 legs at $0.09-0.15 half-width each (SPY/QQQ, engine). The 2-wide versions cost $135-157 max loss. The VRP study already failed at a small cap (desk/specs/sam-bateman__vrp-harvesting-study.md). |
| Any QQQ multi-leg structure | QQQ has a $0.0155 per-leg half-width floor (model_params.json h0), and real QQQ widths match the model (section 2). QQQ T-1 fly entry cost $13.03-31.21 against $5.61-12.03 for IWM. 5-session 1-wide call debit: $10.78-14.54 entry cost. |
| Single long options (1 leg, premium <= $0.52 so max loss <= $60) | Fewer legs, but at $0.52 the option is far out of the money and pays the vol premium. Long options lost and did not beat random out of sample (docs/findings.md section 1). |
| Unconditional drift: 1-wide bull spread every week | Already failed: ungated 5-session call debit -$9.59 (desk/results/regime.md). |
| Skipping scheduled-event days | The events calendar starts in 2022 (desk/PREREG.md, Data), so design cannot test a filter. Logged per trade instead. |
| Selling event-day vol (expiry the day after CPI/FOMC) | Needs event dates before 2022 (not found) and daily expiries (SPY from 2022-11, engine.expiry_listed). Under 100 trades and no design period. |
| Pre-FOMC drift, pre-holiday drift | FOMC dates before 2022: not found. Pre-holiday days with a same-day Friday expiry: about 4-5 a year from 2010-06 [Uncertain count], so under 100 trades in design plus validation; on other pre-holiday days the trade pays an exit bid/ask on unexpired legs. |
| Any intraday entry or exit (gap fades, stops inside the day, 0-1 DTE intraday) | No real intraday option prices before 2026 (desk/lab/calibration.md, expired option bars), so gate 9 can never be met. |
| Limit-at-mid entries; re-runs of saty, 0DTE credit, IWM dip, regime gates, originals H1-H5 | Adversely selected or retired (desk/PREREG.md v2 amendment; desk/results/originals.md). H1 here differs from originals H3: monthly expiries entered at a close, T-1 horizon, IWM, a ticker-specific v2 IV gate, and no QQQ. |

## 5. Honest prior

Both kept hypotheses need a gross edge about the size of every edge this lab has measured so far, and none of those survived costs. My expectation is that neither passes. The most likely outcome worth having is a clean answer to two questions on real prices: is short-dated IWM/SPY vol overpriced enough to pay for four legs once, and is the turn-of-month drift larger than the bid/ask? [Likely]

## Amendments
(none)
