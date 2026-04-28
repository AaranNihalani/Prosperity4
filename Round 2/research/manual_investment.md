# Manual Challenge: Invest & Expand

## Objective

You choose percentages for:

- `Research`
- `Scale`
- `Speed`

with total allocation `<= 100`.

The score is:

`PnL = Research(x) * Scale(y) * SpeedMultiplier(z_rank) - BudgetUsed`

Where:

- `Research(x) = 200000 * log(1 + x) / log(101)`
- `Scale(y) = 7 * y / 100`
- `BudgetUsed = 500 * (x + y + z)`
- `SpeedMultiplier` is rank-based between `0.1` and `0.9`

## Deterministic Optimum If Speed Did Not Matter

Ignoring the rank uncertainty in Speed, the best use of the full budget is:

- `Research = 23`
- `Scale = 77`
- `Speed = 0`

This is the best `Research × Scale` tradeoff. But it assumes you are happy to risk a bottom-tier speed multiplier, which is strategically weak.

## Why Speed Still Matters

The gross `Research × Scale` base is large enough that small changes in the speed multiplier are worth a lot.

With the deterministic optimum `23 / 77 / 0`:

- if you get only `0.1` speed, score is about `24,233`

With a more balanced allocation `19 / 61 / 20`:

- if speed only gets you `0.1`, score is about `5,434`
- if speed gets you `0.2`, score is about `60,868`
- if speed gets you `0.3`, score is about `116,303`
- if speed gets you `0.5`, score is about `227,171`

So paying for speed is rational if it moves you meaningfully up the ranking.

## Recommended Submission

I would submit:

- `Research = 19`
- `Scale = 61`
- `Speed = 20`

Reason:

- keeps the same efficient research/scale balance
- still gives a meaningful speed spend
- does not overcommit into a pure speed arms race

If you want a more aggressive rank play, the next step up is:

- `Research = 18`
- `Scale = 57`
- `Speed = 25`

I would not go more aggressive than that without clearer evidence about how much the field is spending on speed.

## Final Recommendation

Primary recommendation:

- `19 / 61 / 20`

Backup if you want more speed insurance:

- `18 / 57 / 25`
