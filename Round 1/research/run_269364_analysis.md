# Run 269364 Analysis

## Result

- Total algo PnL: `12733.25`
- `ASH_COATED_OSMIUM`: `12733.25`
- `INTARIAN_PEPPER_ROOT`: `0.0`

This was not a balanced two-product run. The final result came entirely from Osmium. Pepper contributed nothing.

## What Changed In The Official Evaluation

The official evaluation day for `INTARIAN_PEPPER_ROOT` was not the same level regime as the earlier development runs.

- Earlier fitted regime:
  - roughly `11998.5 -> 13000.0`
- Official final regime:
  - roughly `12998.5 -> 13999.5`

The shape stayed the same, but the entire path shifted up by another `+1000`.

## Why Pepper Failed

The submitted trader used:

- an exact timestamp reference curve from the old Pepper day
- an online offset estimate
- but only `70%` of that offset in the final fair value

The relevant formula in the submitted trader was:

```python
adjusted_fair = reference + 0.70 * offset + 0.85 * micro_gap - 0.20 * ret1
```

On the final official day, the raw offset was about `+1000` for the whole run. Because only `70%` of that offset was used, the trader priced Pepper about `300` below the live market all day.

Representative points:

- `timestamp=0`
  - reference: `11998.7`
  - live mid: `12998.5`
  - computed fair: `12698.56`
  - fair gap: `-299.94`
- `timestamp=100000`
  - reference: `12101.3`
  - live mid: `13100.0`
  - computed fair: `12800.39`
  - fair gap: `-299.61`
- `timestamp=500000`
  - reference: `12500.45`
  - live mid: `13500.0`
  - computed fair: `13200.135`
  - fair gap: `-299.865`
- `timestamp=999900`
  - reference: `12999.8`
  - live mid: `13999.5`
  - computed fair: `13699.59`
  - fair gap: `-299.91`

So the failure was not that Pepper stopped trending. It trended exactly the way the earlier data suggested. The failure was that the model was overfit to the previous day-level and then deliberately under-applied the new offset.

## Why Osmium Still Made Money

Osmium stayed on the anchored mean-reversion engine and produced:

- final PnL: `12733.25`
- max drawdown: `601.6875`
- final position: `63`

So the final official result was carried by one product only.

## Actual Root Cause

The trader was overfit on Pepper in a specific way:

- correct path shape
- incorrect absolute level adaptation

That is why the algorithm underperformed the field despite a decent absolute result. Anyone who handled the extra `+1000` Pepper shift correctly had access to a much larger edge.

## Practical Takeaway

For future work, the Pepper lesson is:

- do not anchor to a single historical level
- treat the level shift as first-class
- if the shape is trusted, the live offset must be applied nearly fully

The main Round 1 algorithmic miss was not Osmium. It was failing to monetize Pepper at all on the official day.
