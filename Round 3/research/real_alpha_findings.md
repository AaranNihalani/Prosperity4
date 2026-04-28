# Round 3 Real Alpha Findings

## Main Conclusion

The dominant Round 3 edge is not static option pricing and it is not a hidden-path fit.

It is **opening-anchor mean reversion with aggressive inventory recycling** across nearly every active product:

- `HYDROGEL_PACK`
- `VELVETFRUIT_EXTRACT`
- `VEV_4000`
- `VEV_4500`
- `VEV_5000`
- `VEV_5100`
- `VEV_5200`
- `VEV_5300`
- smaller but still positive in `VEV_5400` / `VEV_5500`

`VEV_6000` and `VEV_6500` have essentially no value and should stay disabled.

## Why The Previous Traders Failed

The failed traders were solving the wrong problem:

1. Static Black-Scholes / smile fair underpriced OTM vouchers and created bad naked shorts.
2. Surface-heavy relative-value logic missed the much larger intraday oscillation alpha.
3. The later aggressive rebuild held inventory through the drawdown instead of recycling it back to the anchor.

The execution path from `371927` shows the consequence:

- `HYDROGEL_PACK`: `-5004.38`
- `VEV_4000`: `-1748.81`
- `VEV_4500`: `-1537.81`
- `VEV_5200`: `-2064.12`

Those are not random losses. They came from owning the right products in the wrong style.

## Strongest Evidence

### Hydrogel

Using the three sample days only, a simple band strategy around the fixed `10000` anchor is already very large:

- band `10`: mean about `36.0k`
- band `15`: mean about `43.1k`
- band `20`: mean about `42.9k`
- band `25`: mean about `45.1k`

This is why leaderboard Hydrogel numbers in the `40k+` range are plausible.

### Velvetfruit Extract

A simple opening-anchor recycler is also strongly positive across all three sample days:

- best tested band `10`
- sample PnL:
  - day 0: `30.0k`
  - day 1: `32.5k`
  - day 2: `22.5k`

So Velvetfruit is not just a hedge variable. It has its own cyclic alpha.

### Voucher Strip

Per-product opening-anchor recyclers are also strongly positive in the sample:

- `VEV_4000`, best band `30`: mean `27.2k`
- `VEV_4500`, best band `30`: mean `30.2k`
- `VEV_5000`, best band `10`: mean `38.2k`
- `VEV_5100`, best band `10`: mean `38.8k`
- `VEV_5200`, best band `10`: mean `38.0k`
- `VEV_5300`, best band `5`: mean `17.4k`
- `VEV_5400`, best band `3`: mean `7.25k`
- `VEV_5500`, best band `2`: mean `3.54k`

The important point is not the exact backtest size. The important point is that the signal is broad and cross-day stable.

## What Is Robust And What Is Not

### Robust

- opening-anchor reversion
- Hydrogel fixed anchor near `10000`
- product-specific band sizes
- fast flattening as price comes back toward the anchor
- only light cross-strike residual adjustment where it clearly helps (`VEV_5200`, `VEV_5300`)

### Not Robust

- static Black-Scholes fair as the main signal
- large naked OTM shorts
- treating Velvetfruit only as a hedge
- buying and holding large voucher inventory through the whole drawdown

## Practical Trading Direction

1. `HYDROGEL_PACK`
   - trade as the main inventory-recycling product
   - fixed anchor near `10000`
   - large size
   - flatten aggressively near anchor

2. `VELVETFRUIT_EXTRACT`
   - trade its own opening-anchor oscillation
   - stop treating it mostly as hedge drag

3. Vouchers
   - trade each active strike around its own opening anchor
   - keep `VEV_5000` / `VEV_5100` as largest risk
   - allow `VEV_4000` / `VEV_4500` because sample support is real
   - keep only a modest residual adjustment on `VEV_5200` / `VEV_5300`
   - disable `VEV_6000` / `VEV_6500`

## Core Insight

The real alpha is not predicting where the products should go by close.

The real alpha is that the market repeatedly moves too far away from a stable intraday reference, and the profitable response is to recycle inventory back toward that reference at scale.
