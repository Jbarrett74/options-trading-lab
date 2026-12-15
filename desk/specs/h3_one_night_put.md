# H3 one-night bull put spread (pre-registered 2026-12-15, before any H3 result)

Idea: options one session before expiry looked about 6-7% overpriced at the mid (v2designs H1 work). Sell that premium with a 2-leg put spread, held one night to expiry, so the bid/ask is paid once.

Rules
- Enter at the 4pm close one session before expiry. Hold to expiry, settle at the expiry close.
- Short put at the first strike at or below the close (SPY and IWM $1 strikes), long put $1 lower.
- If conservative max loss plus fees is over $60, move both strikes up $1 until it fits.
- Pricing: engine "adopted" mode, scaled to 2026-12-11 price levels as in H1. Sell at bid, buy at ask, $0.04 per contract per leg.

Variants (3, so the t bar stays 2.0)
- S-M: SPY monthly expiries, 2005 on.
- S-W: SPY every Friday expiry (Thursday on holidays), 2010 on.
- I-M: IWM monthly expiries, 2005 on.

Baseline for gate 8: the mirror bear call spread (short call at first strike at or above the close, long $1 higher) on the same nights. H3 must beat it by t >= 2 on the paired difference.

Order: design only. Validation only for a variant positive at x1.0 and x1.5 with t >= 2 on design. Holdout only after validation passes. Gate 9 on real Robinhood closes 1 session before monthly expiries (desk/lab/realopt) for any survivor.

Known gap: the SPY bid/ask model is fitted on 2026 quotes and was not refit for this test. [Uncertain] for older years.
