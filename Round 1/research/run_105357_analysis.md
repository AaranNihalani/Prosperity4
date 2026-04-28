# Run 105357 Analysis

Submission log analyzed from:

- `Round 1/logs/105357/105357.json`
- `Round 1/logs/105357/105357.py`

Baseline comparison:

- `Round 1/research/run_104635_analysis.md`

## Headline Result

- Final PnL: `3796.65625`

This is better than `104635`, but only modestly:

- `104635`: `3639.8125`
- `105357`: `3796.65625`
- improvement: `+156.84375`

That is not enough. The run moved in the right direction, but it is still far below the stronger public baselines.

## Product Split

### 104635

- `ASH_COATED_OSMIUM`: `2205.71875`
- `INTARIAN_PEPPER_ROOT`: `1434.09375`

### 105357

- `ASH_COATED_OSMIUM`: `2134.0625`
- `INTARIAN_PEPPER_ROOT`: `1662.59375`

### Difference

- `ASH_COATED_OSMIUM`: `-71.65625`
- `INTARIAN_PEPPER_ROOT`: `+228.5`

The new trader clearly improved Pepper Root and gave some of that back in Osmium. The Pepper change was directionally correct.

## Risk / Path Quality

### 104635

- peak: `3650.109375`
- final: `3640.98828125`
- min: `-7.6484375`
- max drawdown: `73.5703125`

### 105357

- peak: `3922.3984375`
- final: `3796.078125`
- min: `-7.6484375`
- max drawdown: `133.9375`

Interpretation:

- risk increased, but it is still small in absolute terms
- this is still a conservative run
- the trader is nowhere near a blow-up regime

That matters because it means the next move can still be to monetize harder rather than to de-risk.

## What We Learned

## 1. The exact Pepper Root path model helped

The product improvement came from Pepper Root, not Osmium.

That validates the core Round 1 conclusion:

- `INTARIAN_PEPPER_ROOT` should be treated as a timestamp path plus small live offset
- not a flat anchor
- not a rough linear trend

## 2. Pepper Root fair value is now basically solved

Using valid live snapshots only, the live day stayed extremely close to the sample day-0 reference curve:

- correlation to the reference path: about `0.9960`
- mean absolute error: about `1.58`
- median offset: about `-0.27`
- 5th to 95th percentile offset band: about `[-6.18, 4.20]`

This is a strong result.

It means the remaining gap is not:

- wrong fair value direction
- wrong path shape
- wrong day-level alignment

The remaining gap is execution and monetization.

## 3. There are very few obvious aggressive Pepper opportunities

Using the valid-path fair reference, the live day only had a small number of clearly marketable top-of-book deviations:

- obvious buy-take spots: about `15`
- obvious sell-take spots: about `13`

So top-tier Pepper PnL cannot come mainly from obvious crossing.

It has to come from:

- very close passive quoting around a known fair
- repeated inventory recycling
- larger size when the fair is trustworthy

That is the biggest practical conclusion from this run.

## 4. Osmium gave money back

Osmium remains profitable, but the latest rewrite reduced its contribution:

- `2205.72 -> 2134.06`

This suggests the Pepper improvements were worthwhile, but the Osmium changes should not have been bundled in as-is.

Osmium still looks like:

- anchored around `10000`
- short-horizon mean reverting
- spread-driven

It likely needs more scale, but not a weaker edge threshold.

## Why We Are Still Far From 9.5k+ and 20k

The current trader is still under-monetizing both products.

### Pepper Root

The fair model is accurate enough now that the edge should come from acting more like a confident market maker:

- quote closer to the touch
- quote larger
- let inventory recycle repeatedly near fair

Right now Pepper is still behaving like a cautious fair-value trader.

### Osmium

Osmium is making money, but not being pushed hard enough to compensate for Pepper still being too passive.

## Next Steps

## Priority 1: Monetize Pepper Root much harder

This is the cleanest next step.

What to change:

- reduce Pepper offset learning influence further
  - the live offset is tiny
  - the reference path is doing almost all the work
- quote at or extremely near the touch whenever Pepper fair is inside the spread
- increase Pepper passive size materially
- allow Pepper inventory to run closer to the exchange limit before skewing away

Practical interpretation:

- treat Pepper as a high-confidence spread-harvest product
- not as a product where we wait for large mispricings

## Priority 2: Separate Pepper and Osmium tuning again

The latest run improved Pepper and hurt Osmium.

So the next trader revision should:

- keep the Pepper fair-model improvement
- revert or re-tighten only the Osmium execution changes that reduced PnL

Do not blend both product changes together again and then guess from the aggregate result.

## Priority 3: Push size, not signal complexity

The data does not justify another signal hunt yet.

What it justifies is:

- more Pepper size
- tighter Pepper quoting
- slightly more Osmium size

The model is already good enough to justify a more aggressive monetization pass.

## Concrete Recommendation

If making one strong next iteration, do this:

1. Keep the exact Pepper day-0 reference curve.
2. Cut Pepper quote gap to the minimum that still keeps both sides live.
3. Increase Pepper passive sizes substantially.
4. Let Pepper inventory stay larger before skewing away.
5. Restore Osmium toward the more profitable prior settings, then scale its passive size separately.

## Bottom Line

`105357` proves the Pepper path idea is correct.

The trader is still missing a large edge, but the missing edge is not mysterious anymore:

- Pepper fair is accurate
- Pepper is under-monetized
- Osmium is still profitable but not optimized

That is a much better place to be than a run where the model itself is still wrong.
