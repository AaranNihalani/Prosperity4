# Manual Challenge: Ornamental Bio-Pods

## Setup

Each counterparty has a reserve price uniformly distributed on:

- `670, 675, 680, ..., 920`

You submit two bids:

- `b1`
- `b2`

with `b1 <= b2`.

Rules:

- if `reserve < b1`, they trade at `b1`
- else if `reserve < b2`, they may trade at `b2`
- if `b2 >= avg_b2`, there is no penalty
- if `b2 < avg_b2`, the second-leg PnL is penalized by

`((920 - avg_b2) / (920 - b2))^3`

All acquired inventory is sold at `920`.

## Raw Optimization With No Second-Bid Penalty

Ignoring the average-second-bid penalty, the discrete optimum over the allowed 5-point grid is:

- `b1 = 750`
- `b2 = 835`

This maximizes:

- first-leg captures at a high margin
- second-leg captures additional reserve prices without overpaying too much

On the discrete reserve grid, this pair gives the highest total raw profit.

## Best Response Against The Field Average

I computed the best response for fixed `avg_b2` values. Result:

- for `avg_b2` from `700` up to `835`, the best response remains:
  - `750 / 835`
- once `avg_b2` rises above `835`, the best response moves upward gradually:
  - around `850`, best response becomes roughly `760 / 850`
  - around `875`, best response becomes roughly `770 / 875`

So `750 / 835` is not just the raw optimum. It is also the stable best response for a wide range of plausible field averages.

## Symmetric Nash-Style Interpretation

If many teams reason similarly, the natural focal point is:

- `b2 = 835`

because:

- the unconstrained optimum already uses `835`
- it remains a best response when the field average is itself near `835`

That makes `750 / 835` the clean symmetric equilibrium candidate.

## Recommendation

Primary recommendation:

- `Lowest bid = 750`
- `Highest bid = 835`

If you want a tiny amount of safety against a slightly more aggressive field:

- `750 / 840`

But the mathematically clean answer is:

- `750 / 835`
