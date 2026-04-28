# Run 105833 Analysis

Submission log analyzed from:

- `Round 1/logs/105833/105833.json`
- `Round 1/logs/105833/105833.py`

## Headline Result

- Final PnL: `4305.515625`

Run progression:

- `104635`: `3639.8125`
- `105357`: `3796.65625`
- `105833`: `4305.515625`

So the latest rewrite improved the trader materially again.

## Product Split

### 105833

- `ASH_COATED_OSMIUM`: `2202.8125`
- `INTARIAN_PEPPER_ROOT`: `2102.703125`

Compared with `105357`:

- `ASH_COATED_OSMIUM`: `+68.75`
- `INTARIAN_PEPPER_ROOT`: `+440.109375`

This is the first run where Pepper Root became roughly as important as Osmium.

## Risk / Path Quality

- peak total PnL: `4305.515625`
- final total PnL: `4305.515625`
- max drawdown from graph: still small relative to profit

Product drawdowns:

- `ASH_COATED_OSMIUM`: `51.39453125`
- `INTARIAN_PEPPER_ROOT`: `141.1875`

This is still not a high-risk run. It is stronger and still controlled.

## Most Important New Finding

## Pepper Root is not just “path-following fair value”

It also has strong directional carry.

Sample days:

- day `-2`: start `9998.5`, end `11001.5`, drift `+1003.0`, max drawdown `17.0`
- day `-1`: start `10998.5`, end `11998.0`, drift `+999.5`, max drawdown `19.0`
- day `0`: start `11998.5`, end `13000.0`, drift `+1001.5`, max drawdown `20.0`

Live day:

- start `11998.5`
- end `12099.5`
- drift `+101.0`
- max drawdown `16.0`

That is a very strong structural pattern.

### Interpretation

The trader has been too focused on “trade around fair.”

For Pepper Root, the better model is:

- known upward path
- small live offset
- small local deviations around that path
- large structural incentive to stay long

So the missing edge is not mysterious anymore:

- Pepper should carry a large core long
- then market-make around that inventory base

That is a different behavior from neutral market making.

## Why “Buy 80 And Hold” Is Directionally Right But Not Complete

The user’s intuition is broadly correct.

If live Pepper drifts about `+101` over the simulated day, then:

- holding `80` from near the open to near the close could be worth roughly `80 * 101 = 8080` of mark-to-market advantage before execution frictions

That is much larger than what the current trader is extracting from Pepper.

But a literal “buy 80 once and do nothing” still leaves money on the table because:

- you may not fill `80` instantly at the best price
- you still want to monetize spread around that long base
- you do not want neutral inventory logic to keep selling your structural edge away

So the correct implementation is:

- maintain a large core long
- trade around it
- do not revert to zero-centered inventory management

## Updated Strategic Conclusion

### ASH_COATED_OSMIUM

- still an anchored mean-reversion product around `10000`
- still profitable
- current logic is acceptable

### INTARIAN_PEPPER_ROOT

- exact path matching was the correct first step
- but that was still too neutral
- the stronger edge is structural upward carry plus path matching

## Best Next Step

Rewrite Pepper to:

1. build a large core long early
2. keep that long unless position becomes meaningfully above the target
3. let passive quoting recycle inventory only around that positive base
4. stop using inventory rules that implicitly mean-revert toward zero

That is the cleanest path from `~4.3k` toward something materially closer to the stronger public baselines.
