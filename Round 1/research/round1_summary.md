# Round 1 Trading Direction

This note summarizes the first full analytics pass on Round 1 data in `Round 1/data`.

Related files:

- `Round 1/research/ash_coated_osmium_signal_report.md`
- `Round 1/research/intarian_pepper_root_signal_report.md`
- `Round 1/research/ash_coated_osmium_signal_ranking.csv`
- `Round 1/research/intarian_pepper_root_signal_ranking.csv`
- `Round 1/graphs/ash_coated_osmium_price.png`
- `Round 1/graphs/ash_coated_osmium_overlays.png`
- `Round 1/graphs/intarian_pepper_root_price.png`
- `Round 1/graphs/intarian_pepper_root_overlays.png`

## Dataset Summary

- Round 1 sample data includes days `-2`, `-1`, and `0`.
- Each day has `10,000` snapshots per product.
- `ASH_COATED_OSMIUM` has `1,265` trades and `6,593` total traded units in sample.
- `INTARIAN_PEPPER_ROOT` has `1,011` trades and `5,230` total traded units in sample.

## ASH_COATED_OSMIUM

### Market character

- This is the more tradable and more genuinely dynamic product.
- Mid price is still centered very tightly around `10,000`.
- Non-zero sample mean is `10000.20`.
- Non-zero sample range is `9977` to `10023`.
- Spread is wide and stable: mean `16.18`, median `16`, 95th percentile `19`.
- Return autocorrelation is strongly negative: lag-1 return autocorrelation is about `-0.495`.

### What the data says

- Short-horizon mean reversion is strong.
- `zscore`, `RSI7`, `RSI14`, `ret1`, `ret2`, and `ret3` all rank highly.
- `fair_value_delta` / `microprice - mid` is also strongly predictive.
- Spread itself is not predictive. It is an execution condition, not an alpha source.

### Best interpretation

- Treat this as an anchored fair-value product around `10,000`, but with stronger local oscillation than `EMERALDS`.
- Use book pressure and short-term displacement to lean entry and quoting.
- The hidden pattern is not a fixed day path. It is repeatable short-horizon mean reversion.

### Trading direction

Use an anchored mean-reversion market maker:

- Base fair value near `10,000`.
- Adjust fair with `microprice - mid`.
- Fade large one-step and multi-step deviations.
- Cross only when book price is clearly cheap or rich versus fair.
- Use passive quotes most of the time because the spread is wide.
- Keep inventory bounded; this product should pay via repeated spread capture and reversion, not big directional holds.

### Practical first trader shape

- Fair value: `10000 + a * (microprice - mid) + b * short_term_reversion_signal`
- Aggressive buy: best ask below fair by `3-5` ticks
- Aggressive sell: best bid above fair by `3-5` ticks
- Passive quoting: one or two levels inside the spread with inventory skew
- Inventory policy: tighter than the exchange limit; do not let it drift to `80`

## INTARIAN_PEPPER_ROOT

### Market character

- This is the controlled, pattern-heavy product.
- It is not fixed to one anchor the way `EMERALDS` was.
- Its level shifts upward by roughly `1,000` each day:
  - day `-2`: mean `10499.96`
  - day `-1`: mean `11500.03`
  - day `0`: mean `12500.17`
- Raw cross-day timestamp-path correlations are extremely high: about `0.99994`.
- Within a day, the path is smooth and predictable.
- Return autocorrelation is also strongly negative: lag-1 return autocorrelation is about `-0.501`.

### What the data says

- `zscore`, `RSI7`, `RSI14`, `momentum`, and `ret5` all rank very highly.
- `fair_value_delta` is also strong.
- The signal reports say this product is very forecastable, but the deeper insight is stronger:
  the intraday path is almost the same every day, just shifted upward.

### Best interpretation

- This is the round’s most exploitable fair-value product.
- Do not model it as a flat anchor.
- Model it as a deterministic intraday path with a daily level shift.

### Trading direction

Use a path-tracking fair-value model:

- Build a reference curve from the sample path indexed by timestamp.
- Estimate the live day offset from observed prices during the first few snapshots.
- Fair value becomes `reference_curve[timestamp] + estimated_offset`.
- Then trade deviations around that moving fair value.

### Practical first trader shape

- Precompute the day `0` price path by timestamp.
- During live trading, estimate:
  - `offset = running median(mid - reference_curve[timestamp])`
- Fair value:
  - `reference_curve[timestamp] + offset`
- Aggressive buy:
  - best ask below fair by `2-4` ticks
- Aggressive sell:
  - best bid above fair by `2-4` ticks
- Passive quoting:
  - very close to fair
- Inventory:
  - keep moderate, but this product should tolerate more confidence than osmium because the fair path is much clearer

### Important implication

- If the live days continue the same structure, expect day-to-day level progression rather than a flat steady value.
- The key job is estimating the day offset quickly and then staying glued to the path.

## Recommended Priorities

1. Build `INTARIAN_PEPPER_ROOT` first around the timestamp path plus live offset.
2. Build `ASH_COATED_OSMIUM` second as an anchored mean-reversion market maker around `10,000`.
3. Keep the two products conceptually separate:
   `INTARIAN_PEPPER_ROOT` is a path-following fair-value problem.
   `ASH_COATED_OSMIUM` is a short-horizon mean-reversion and spread-capture problem.

## What To Do Next

1. Generate a Round 1 trader skeleton that keeps product logic isolated.
2. Implement Pepper Root fair value from a timestamp reference path and live offset estimate.
3. Implement Osmium as a simpler anchored trader using microprice and z-score.
4. Test inventory limits conservatively first, then scale.
