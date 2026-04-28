# Run 365348 Analysis

## Result

- Total PnL: `-35033.30078125`

Product breakdown:

- `HYDROGEL_PACK`: `-1857.375`
- `VELVETFRUIT_EXTRACT`: `-1632.625`
- `VEV_4000`: `222.31640625`
- `VEV_4500`: `253.630859375`
- `VEV_5000`: `1168.1640625`
- `VEV_5100`: `560.29296875`
- `VEV_5200`: `-736.26171875`
- `VEV_5300`: `5.5830078125`
- `VEV_5400`: `-14724.2314453125`
- `VEV_5500`: `-18292.794921875`
- `VEV_6000`: `0.0`
- `VEV_6500`: `0.0`

This was a voucher-surface blow-up, not a small execution mistake.

## What Failed

The trader systematically underpriced the out-of-the-money vouchers.

At the open, with `VELVETFRUIT_EXTRACT` around `5267.5`, the model fair values were:

- `VEV_5000`: `269.00` vs market mid `270.0`
- `VEV_5100`: `175.09` vs market mid `179.0`
- `VEV_5200`: `96.94` vs market mid `104.0`
- `VEV_5300`: `43.65` vs market mid `53.0`
- `VEV_5400`: `12.39` vs market mid `17.0`
- `VEV_5500`: `4.06` vs market mid `6.5`

The underpricing gets worse the farther out of the money the voucher is.

That directly explains the final positions:

- `VEV_5100`: `-300`
- `VEV_5200`: `-300`
- `VEV_5300`: `-300`
- `VEV_5400`: `-300`
- `VEV_5500`: `-271`

The trader believed those were rich to fair and sold them heavily. That was wrong.

## Why The Model Was Wrong

The biggest modeling mistake was time-to-expiry treatment.

In Round 3 live trading:

- `TTE = 5d`

But the historical data available in the capsule is from earlier rounds, where the option surface still reflects longer expiry than the live round.

The model used:

- Black-Scholes-style pricing
- static strike volatility priors estimated from the historical sample
- `TTE = 5d`

That combination compressed fair values too much for OTM vouchers.

In practice:

- the live market was pricing substantially more time value into the OTM strikes than the model allowed
- the trader interpreted that as mispricing and sold into it
- because position limits are large (`300` per voucher), the error compounded fast

## Why The Loss Grew Even Though Prices Barely Moved

Example:

- `VEV_5400` opened at `17.0` and closed at `16.0`
- final PnL: `-14724.23`

That means the loss was not caused by a giant market move.

It was caused by:

- repeatedly selling at prices the model considered rich
- accumulating a very large short position
- doing so at a model fair that was consistently too low

Same story for `VEV_5500`:

- opened `6.5`, closed `6.5`
- final PnL: `-18292.79`

So this was a structural fair-value failure, not a volatility shock.

## Secondary Problems

The underlyings were also weak:

- `HYDROGEL_PACK`: `-1857.375`
- `VELVETFRUIT_EXTRACT`: `-1632.625`

But those are not the main cause of the blow-up. The option shorts dominate the loss.

## Actual Lesson

Round 3 is **not** solved by:

- plugging a static implied-vol surface into Black-Scholes
- then extrapolating down one more day of expiry

That is exactly what caused the failure.

The safer next direction is:

- infer fair value from the live cross-section itself
- use historical data only as shape prior
- cap risk far harder on OTM vouchers until the live surface is learned
