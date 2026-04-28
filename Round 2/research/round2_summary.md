# Round 2 Summary

## Dataset

- Price samples: `10,000` timestamps per day, `3` sample days
- Products:
  - `ASH_COATED_OSMIUM`
  - `INTARIAN_PEPPER_ROOT`

Generated visuals:

- [ash_coated_osmium_price.png](/Users/aarannihalani/Downloads/Prosperity/Round%202/graphs/ash_coated_osmium_price.png)
- [ash_coated_osmium_overlays.png](/Users/aarannihalani/Downloads/Prosperity/Round%202/graphs/ash_coated_osmium_overlays.png)
- [intarian_pepper_root_price.png](/Users/aarannihalani/Downloads/Prosperity/Round%202/graphs/intarian_pepper_root_price.png)
- [intarian_pepper_root_overlays.png](/Users/aarannihalani/Downloads/Prosperity/Round%202/graphs/intarian_pepper_root_overlays.png)

Signal reports:

- [ash_coated_osmium_signal_report.md](/Users/aarannihalani/Downloads/Prosperity/Round%202/research/ash_coated_osmium_signal_report.md)
- [intarian_pepper_root_signal_report.md](/Users/aarannihalani/Downloads/Prosperity/Round%202/research/intarian_pepper_root_signal_report.md)

## ASH_COATED_OSMIUM

### Behavior

- Opens and closes very close to `10000`
- Daily drift is small:
  - day `-1`: `9991.0 -> 10002.0`
  - day `0`: `10003.0 -> 10008.0`
  - day `1`: `10008.0 -> 9993.0`
- Median spread is `16`
- Lag-1 mid-return autocorrelation is about `-0.5` on every day

### What matters

Osmium is still a strong short-horizon mean-reversion product. The Round 2 signal sweep says the strongest features are:

- `zscore`
- `rsi7`
- `rsi14`
- `ret1`, `ret2`, `ret3`
- `micro_gap`

Book imbalance remains weak. The edge is mostly local displacement versus anchor, not directional order-book trend.

### Trading direction

- Keep Osmium anchored around `10000`
- Trade it as touch-focused mean reversion
- Use:
  - rolling z-score
  - short returns (`ret1`, `ret2`)
  - microprice gap
- Favor tighter passive quoting over more aggressive crossing
- Use extra market access to improve fill rate, not to invent a new directional view

## INTARIAN_PEPPER_ROOT

### Behavior

- Massive structural upward carry every day:
  - day `-1`: `11001.5 -> 11999.5` (`+998.0`)
  - day `0`: `11998.5 -> 13000.0` (`+1001.5`)
  - day `1`: `13000.0 -> 13999.5` (`+999.5`)
- Median spread is `13`, `14`, then `15`
- Lag-1 mid-return autocorrelation is about `-0.5`

### What matters

Pepper has two simultaneous properties:

1. strong deterministic upward drift of about `+1000` over the day
2. local short-horizon mean reversion around that drift path

The critical anti-overfitting point is:

- the drift is stable
- the absolute level shifts by about `+1000` day to day
- the exact timestamp-by-timestamp wiggle pattern is **not** stable enough to hard-code

The day-to-day raw mid-price path correlations are low once you stop relying on the level shift. So do **not** reuse the Round 1 mistake of trusting one historical path too literally.

### Trading direction

- Treat Pepper as a structural long product first
- Build a large core long early, close to the `80` limit
- Let the fair value be:
  - live opening level
  - plus a linear carry term of roughly `timestamp / 1000`
  - plus a small live offset / microprice adjustment
- Do not hard-code an old absolute reference curve
- Trade small local dips/rebounds around the long base, but do not recycle away the carry edge

Practical implication:

- if the live day resembles the sample days, a near-max long Pepper position is the biggest single source of Round 2 PnL
- this is the path to `100k+`, not Osmium alone

## Market Access Fee

The extra 25% quotes matter most when:

- accumulating Pepper early
- improving Osmium touch fills

Because the Pepper carry edge is so large, missing extra access to the early Pepper book can be expensive. I would not bid trivially low.

Recommended production bid:

- `bid() -> 1500`

Reason:

- high enough to be a serious bid
- low enough that the fee is unlikely to neutralize the actual value of access
- avoids overpaying for an execution improvement that is only marginal, not transformational

## Recommended Round 2 Trader Shape

### Pepper

- dynamic fair using live opening level and fixed drift slope
- core target near `80`
- aggressive early accumulation
- only small sells above the core long

### Osmium

- `10000` anchor
- rolling z-score + short-return mean reversion
- top-of-book passive market making
- selective aggressive takes only on larger dislocations

## Bottom Line

If you want to avoid Round 1 overfitting:

- trust Pepper drift
- do **not** trust a fixed historical Pepper level
- keep Osmium execution-focused
- pay a meaningful but not extreme MAF to improve early fills
