# Run 275131 Analysis

## Result

- Total PnL: `7965.578125`
- `ASH_COATED_OSMIUM`: `727.328125`
- `INTARIAN_PEPPER_ROOT`: `7238.25`

Sharpe-like metric from `graphLog` step changes:

- `0.41500333127431094`

Final positions:

- `ASH_COATED_OSMIUM`: `-20`
- `INTARIAN_PEPPER_ROOT`: `78`

## What Worked

Pepper carried the run.

- Pepper PnL: `7238.25`
- Pepper max drawdown: `659.1875`
- Pepper ended near the limit at `78`

The hidden testing day still had positive carry:

- open mid: `13000.0`
- close mid: `13100.0`
- drift: `+100.0`

For a near-max long Pepper position, the simple carry upper bound is:

- `72` long -> `7200`
- `76` long -> `7600`
- `78` long -> `7800`
- `80` long -> `8000`

So the current run already captured most of the simple carry edge available on the visible test day.

## What Did Not Work

Osmium was the main miss.

- Osmium PnL: only `727.328125`
- Osmium max drawdown: `391.71875`

That is much too low relative to the total target. If Round 2 is going to scale meaningfully, it needs a much stronger Osmium contribution.

## Important Caveat On Pepper

Pepper made money, but the hidden test day exposed a model mismatch:

- sample days drifted about `+1000`
- this hidden test day drifted only `+100`

The current Pepper model uses:

- live opening anchor
- fixed carry slope of roughly `+1000` over the day

That was directionally right here, so it still made money. But the slope magnitude was too strong relative to the hidden test day.

So Pepper is:

- profitable
- directionally correct
- but still at some risk of over-assuming carry magnitude

## Main Gap

The gap is not primarily Pepper.

Pepper already produced about `7.2k` out of a rough `7.8k-8.0k` carry ceiling on this hidden day.

The bigger missing piece is Osmium:

- current logic is too weak relative to the opportunity set
- it is not monetizing enough of the anchored mean-reversion edge

## Practical Conclusion

Next iteration priorities:

1. Keep Pepper profitable, but reduce dependence on a hard `+1000/day` slope assumption
2. Increase Osmium contribution substantially
3. Treat MAF as secondary during testing, since it is ignored in the local evaluation and submission test

The current run is best understood as:

- Pepper mostly doing its job
- Osmium underperforming badly
