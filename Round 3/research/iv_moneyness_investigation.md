# Round 3 IV And Moneyness Investigation

## Scope

This note focuses on the robust option-surface signals available from the Round 3 sample days, without fitting the exact hidden-run path.

## Main Conclusions

1. The voucher market has a stable implied-volatility smile.
2. The most stable structure is not the absolute IV level but the **cross-strike ladder**.
3. IV residuals versus a fitted smile do carry some alpha, but it is modest and uneven by strike.
4. The previous blow-up came from treating tight-spread OTM vouchers as rich when the fair model was too low.
5. The safest exploitable alpha is:
   - long-or-flat in `VEV_5400` and `VEV_5500`
   - live ladder-relative value in `VEV_5000` to `VEV_5300`
   - small underlying hedge only

## Implied Volatility Shape

Using Black-Scholes inversion at `TTE = 5d`, median sample-day IVs were:

- Day 0:
  - `4000`: `0.3560`
  - `4500`: `0.2058`
  - `5000`: `0.2958`
  - `5100`: `0.2990`
  - `5200`: `0.2945`
  - `5300`: `0.2937`
  - `5400`: `0.2777`
  - `5500`: `0.3016`
- Day 1:
  - `4000`: `0.3566`
  - `4500`: `0.2050`
  - `5000`: `0.2728`
  - `5100`: `0.2688`
  - `5200`: `0.2798`
  - `5300`: `0.2828`
  - `5400`: `0.2630`
  - `5500`: `0.2843`
- Day 2:
  - `4000`: `0.3590`
  - `4500`: `0.2081`
  - `5000`: `0.2550`
  - `5100`: `0.2452`
  - `5200`: `0.2532`
  - `5300`: `0.2601`
  - `5400`: `0.2431`
  - `5500`: `0.2666`

This is a coherent smile. It does not justify treating each voucher as an unrelated price series.

## Smile Residuals

A quadratic fit of IV against moneyness on each day showed:

- residual medians are small around `5000` to `5500`
- `4000` and `4500` are persistently below the fitted smile
- `5000`, `5200`, and `5300` are slightly above the fitted smile on average
- `5400` is slightly below the fitted smile on average

That means the broad smile is stable. The market is not wildly repricing the whole surface. The useful trades are therefore local relative-value moves, not large static smile bets.

## Does IV Residual Mean-Revert?

Using per-timestamp smile fits and then checking future 20-step voucher returns:

- `VEV_5000`: cheap IV residuals tend to be followed by positive returns across all three days
- `VEV_5200`: same, and more consistently than the plain-price signal
- `VEV_5300`: same, though weaker
- `VEV_5400` and `VEV_5500`: rich IV residuals tend to be followed by negative returns, but their spreads are too tight and the sizing risk is too asymmetric to lean hard on the short side
- `VEV_5100`: weakest of the core strikes; the residual signal is not reliable enough on its own

This is real alpha, but not enough to justify large naked shorts in the OTM names.

## Most Stable Structural Signal

The strongest stable relationship is the call-price ladder between adjacent strikes:

- `5000-5100`
- `5100-5200`
- `5200-5300`
- `5300-5400`
- `5400-5500`

These price differences were remarkably stable across all sample days and also matched the logged live run.

That is stronger evidence than any absolute IV prior.

## What This Means For Trading

The defensible voucher engine should be:

1. Fit or infer live cross-strike fair from the observed ladder.
2. Compute per-strike residuals to that live ladder or smile.
3. Buy cheap residuals in `VEV_5000`, `VEV_5200`, and selectively `VEV_5300`.
4. Avoid large shorts in `VEV_5400` / `VEV_5500`.
5. Keep `VELVETFRUIT_EXTRACT` hedge small enough that it does not dominate PnL.

## What This Does Not Support

This investigation does **not** support:

- static Black-Scholes fair with fixed strike vols as the main model
- heavy outright shorting of the OTM strip
- fitting the exact hidden-day path and then buying dips mechanically

Those are the same categories that produced the earlier failures.
