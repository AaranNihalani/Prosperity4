# Voucher Surface Report

## Interpretation Of The Image Clue

The image in the data capsule is Magritte's *La trahison des images*:

- "This is not a pipe."

The useful trading interpretation is:

- a voucher is not the underlying
- do not treat the ten vouchers as ten unrelated delta-1 products
- treat them as one option surface linked to `VELVETFRUIT_EXTRACT`

## What The Surface Looks Like

The voucher prices are highly coherent.

Deep ITM strikes:

- `VEV_4000`
- `VEV_4500`

trade very close to intrinsic value.

Far OTM strikes:

- `VEV_6000`
- `VEV_6500`

sit near the floor and mostly behave like low-probability tail optionality.

The main actionable strikes are:

- `VEV_5000`
- `VEV_5100`
- `VEV_5200`
- `VEV_5300`
- `VEV_5400`
- `VEV_5500`

## Implied Volatility Shape

The median implied-vol smile by strike is stable across the three historical days.

Approximate medians:

- `5000`: `~0.23`
- `5100`: `~0.23`
- `5200`: `~0.23`
- `5300`: `~0.24`
- `5400`: `~0.22`
- `5500`: `~0.24`
- `6000`: `~0.36 -> 0.41`
- `6500`: `~0.54 -> 0.62`

This means:

- near-the-money strikes have a tight and stable surface
- deep OTM strikes carry a much steeper implied-vol premium

## Trading Implication

The cleanest Round 3 voucher approach is:

1. compute a live fair for `VELVETFRUIT_EXTRACT`
2. map each strike to a strike-specific volatility prior
3. price the voucher using that surface at current `TTE = 5d`
4. trade only the mispricings relative to that surface

This is more robust than:

- pure standalone mean reversion in each voucher
- hard-coding one historical voucher path

## Focus Strikes

Primary focus:

- `VEV_5000`
- `VEV_5100`
- `VEV_5200`
- `VEV_5300`
- `VEV_5400`
- `VEV_5500`

Secondary:

- `VEV_4000`
- `VEV_4500`

Low priority:

- `VEV_6000`
- `VEV_6500`

because they are often close to the floor and can be noisy relative to edge.
