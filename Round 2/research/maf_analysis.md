# Market Access Fee Analysis

## What Extra Access Actually Buys

Round 2 extra access gives you `25%` more quotes from the same distribution.

That means:

- it does **not** change fair value
- it does **not** create a new alpha source
- it only increases the set of tradable quotes you can interact with

So the value of the MAF is the incremental profit from extra execution opportunities.

## Break-Even Condition

Let:

- `P0` = expected profit without extra access
- `ΔP` = expected incremental profit from extra access
- `b` = Market Access Fee bid that clears

Then the extra access is worth buying only if:

`ΔP > b`

That is the whole break-even line.

## Why The Value Is Smaller Than It First Looks

The biggest Round 2 edge is `INTARIAN_PEPPER_ROOT` carry.

But the sample data shows that even **without** extra access, the visible early ask book is already enough to build the core long quickly.

Visible best-ask volume in the first timestamps:

- first `5` timestamps:
  - day `-1`: `75`
  - day `0`: `57`
  - day `1`: `57`
- first `10` timestamps:
  - day `-1`: `130`
  - day `0`: `114`
  - day `1`: `119`
- first `20` timestamps:
  - day `-1`: `248`
  - day `0`: `226`
  - day `1`: `236`

Position limit is only `80`.

So extra access is **not** the thing that makes the Pepper long possible. The visible book already does that.

This matters because it rules out the biggest overestimate:

- wrong view: "MAF buys me the full Pepper carry edge"
- correct view: "MAF buys me marginally better entry quality, plus more Osmium and Pepper interaction later"

## Upper Bound Intuition

If extra access gave a full `25%` uplift on all access-sensitive profit, then a very profitable strategy could justify a large bid.

But that is too optimistic here:

- Pepper core accumulation is already feasible without it
- Osmium is mostly execution-quality alpha, not a large directional carry
- passive market making does not scale linearly with visible opposing quotes

So the realistic value of access is:

- positive
- useful
- but not large enough to justify a reckless blind-auction bid

## Game Theory

This is a blind top-half auction:

- you do **not** need the highest bid
- you only need to beat the median

That changes the optimization.

In a common-value setting like this, the practical objective is:

- bid low enough that winning is still profitable
- bid high enough that clearing the median is likely

There is no exact closed-form Nash equilibrium here because:

- the value is common, not private
- the field's beliefs matter
- the field's risk tolerance matters

So the right approach is not to pretend there is a unique exact equilibrium. The right approach is to compute a defensible value range and bid inside it with margin.

## Recommended Bid

Recommended MAF:

- `1500`

Why `1500`:

- materially above a trivial bid
- low enough that the fee is very unlikely to wipe out the value of access
- high enough to be competitive if the field is rational rather than reckless

If the field bids far above this, that likely means the field is overpaying for access. In that case, failing to win is not necessarily a mistake.

## Bottom Line

The key conclusion is:

- extra access is worth something
- but it is **not** the main source of Round 2 edge
- the edge is still Pepper carry plus Osmium reversion execution
- so the MAF should be deliberate, not maximal

Recommended production bid:

- `1500`
