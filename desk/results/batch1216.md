# Research batch 2026-12-16, result

Spec: desk/specs/batch_2026-12-16.md (with one amendment). Code: desk/lab/strategies/v2designs/batch1216.py. Output: out/batch1216_design.txt.

Design period 2010-06 to 2017 only. Nothing passed, so validation and holdout were not looked at.

- Baseline: the same 1-wide SPY bull call entered every day lost $7.53 per trade (H5) at conservative fills. The IWM bear put baseline lost $4.36 (H10).
- Best relative result: I1 VIX spike, +$3.94 per trade (n 44, t 0.55), $11.47 better than the baseline (t 1.57). It is negative at costs x1.5 and far from t 3. Fail.
- I3 quarter end -$1.62 (n 85). I2 gap-down reversal -$0.39 (n 26, under 30). Fail.
- I6 pre-holiday -$14.91 (t -2.49). I7 tech leads -$15.33. I9 three down days -$9.89. I10 opex week -$11.17. I8b IWM stretch low -$4.64. Fail.
- I8a IWM stretch high, bear put: -$20.99, n 30, worse than the baseline (t -2.29). The first run before the amendment showed -$23.29 (n 29). Fail either way.
- I4 quiet-market condor cannot fit the $60 cap (1-wide condor max loss about $95). I5 VIX over 30: no trade fit the cap. Both counted as fail.

Reading: the conservative bid/ask on a 1-wide SPY vertical costs about $7-8 per trade, and no trigger here moved the odds enough to cover it. [Likely] All pricing is the model, not real quotes. [Uncertain] for older years.
