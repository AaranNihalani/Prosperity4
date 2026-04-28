# Run 104635 Analysis

Submission log analyzed from:

- `Round 1/logs/104635/104635.json`
- `Round 1/logs/104635/104635.py`

## Headline Result

- Final PnL: `3639.8125`

This is profitable and very stable, but it is clearly below the stronger baselines reported for Round 1.

## Product Split

- `ASH_COATED_OSMIUM`: `2205.71875`
- `INTARIAN_PEPPER_ROOT`: `1434.09375`

So the trader made money in both products. The issue is not a broken engine. The issue is under-monetization.

## Risk / Path Quality

- Peak PnL: `3650.109375`
- Final PnL: `3640.98828125`
- Minimum PnL: `-7.6484375`
- Max drawdown: `73.5703125`

Interpretation:

- This run is extremely clean.
- There is no evidence of bad inventory blow-up or unstable execution.
- The trader is too conservative, not too risky.

## What Went Right

### ASH_COATED_OSMIUM

- Osmium made most of the money.
- The anchored mean-reversion engine is working.
- The live day still behaved like a short-horizon mean-reversion product around `10,000`.
- Current Osmium logic already captures a decent amount of that edge.

### INTARIAN_PEPPER_ROOT

- Pepper Root also made money steadily.
- The core view was correct: this is a path-following fair-value product.

## What We Are Missing

## 1. Pepper Root live path matched sample day 0 almost exactly

The most important finding:

- Live `INTARIAN_PEPPER_ROOT` vs sample day `0`
  - timestamp-path correlation: about `0.99264`
  - mean difference: about `0.106`
  - average absolute error: about `2.117`

This is extremely strong. It means:

- The held-out live day is basically the same path as sample day `0`.
- Our current trader was directionally right, but it used a rough linear approximation:
  - `10000 + timestamp / 1000 + learned offset`
- That approximation leaves money on the table because it ignores the actual local wiggles in the known day-0 path.

### Implication

Pepper Root should not use a generic linear reference.
It should use the actual sample day-0 reference curve by timestamp.

## 2. Pepper Root trader is too passive and too small

The current Pepper Root logic only triggered a small number of obvious aggressive opportunities on the live day:

- obvious buy-take spots: about `15`
- obvious sell-take spots: about `12`

That is not enough to produce top-tier PnL by itself.

So the main Pepper Root edge must come from:

- quoting very close to the true path fair value
- using larger passive size
- recycling inventory repeatedly around that path

Current issue:

- We found the right fair-value concept
- but we are not monetizing it hard enough

## 3. Osmium is profitable, but probably still under-scaled

Osmium produced `2205.71875` with tiny drawdown.

That is good, but it also suggests the same conclusion:

- the trader is leaving room to scale
- especially passive quote size and maybe inventory comfort band

Since the run drawdown was only about `73.6`, the current sizing is clearly not aggressive enough for a serious Round 1 push.

## 4. The main problem is not signal direction

This run does **not** look like:

- wrong sign
- wrong fair value
- trend blindness
- inventory disaster

It looks like:

- correct broad model
- insufficiently accurate Pepper fair value
- insufficiently aggressive monetization

## Best Next Steps

## Priority 1: Replace Pepper Root linear fair value with the exact sample day-0 curve

Instead of:

- `10000 + timestamp / 1000 + offset`

Use:

- `reference_curve_day0[timestamp] + offset`

Where:

- `reference_curve_day0` is loaded from the Round 1 day-0 sample for `INTARIAN_PEPPER_ROOT`
- `offset` is learned online from early observations

This is the single strongest improvement available from the data.

## Priority 2: Quote Pepper Root more aggressively around fair

Because the path is so reliable:

- tighten Pepper quote gaps
- increase Pepper passive size
- allow more Pepper inventory than the current version

In practical terms:

- move quotes closer to fair by about `1` tick
- increase passive size materially
- allow inventory to drift further before skewing away

## Priority 3: Scale Osmium size

Osmium should also be pushed harder:

- larger passive quote sizes
- slightly looser inventory comfort band
- keep the same anchored reversion logic

This run is too safe to be near the ceiling.

## Priority 4: Keep product logic separate

Do not merge the two products into one generalized signal engine.

- Pepper Root: path-following fair value plus close quoting
- Osmium: anchored short-horizon mean reversion

That separation still looks correct.

## Concrete Recommendation

If making one meaningful next change, do this:

1. Replace Pepper Root fair value with the exact sample day-0 timestamp curve.
2. Increase Pepper Root passive size and tighten Pepper quotes.
3. Increase Osmium passive size moderately.

That is the cleanest route from this `~3.6k` run toward something materially better.
