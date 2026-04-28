# Round 3 Summary

Generated visuals:

- [hydrogel_pack_price.png](/Users/aarannihalani/Downloads/Prosperity/Round%203/graphs/hydrogel_pack_price.png)
- [hydrogel_pack_overlays.png](/Users/aarannihalani/Downloads/Prosperity/Round%203/graphs/hydrogel_pack_overlays.png)
- [velvetfruit_extract_price.png](/Users/aarannihalani/Downloads/Prosperity/Round%203/graphs/velvetfruit_extract_price.png)
- [velvetfruit_extract_overlays.png](/Users/aarannihalani/Downloads/Prosperity/Round%203/graphs/velvetfruit_extract_overlays.png)
- [voucher_iv_smile.png](/Users/aarannihalani/Downloads/Prosperity/Round%203/graphs/voucher_iv_smile.png)
- [voucher_time_value_by_strike.png](/Users/aarannihalani/Downloads/Prosperity/Round%203/graphs/voucher_time_value_by_strike.png)

Signal reports:

- [hydrogel_pack_signal_report.md](/Users/aarannihalani/Downloads/Prosperity/Round%203/research/hydrogel_pack_signal_report.md)
- [velvetfruit_extract_signal_report.md](/Users/aarannihalani/Downloads/Prosperity/Round%203/research/velvetfruit_extract_signal_report.md)
- [voucher_surface_report.md](/Users/aarannihalani/Downloads/Prosperity/Round%203/research/voucher_surface_report.md)
- [manual_biopods.md](/Users/aarannihalani/Downloads/Prosperity/Round%203/research/manual_biopods.md)

## HYDROGEL_PACK

Behavior:

- centered near `10000`
- daily drift is small and inconsistent
- spread is wide at about `16`
- strongest signals are:
  - `micro_gap`
  - `imbalance`
  - `book_pressure`

Interpretation:

- Hydrogel is primarily a market-making / local-reversion product
- do not rely on large directional trends

## VELVETFRUIT_EXTRACT

Behavior:

- spreads are tight at about `5`
- drift is modestly upward across days
- standalone predictive signals are weak

Interpretation:

- Velvetfruit matters more as the underlying for the voucher surface than as a pure alpha product on its own
- trade it lightly on its own fair, and also use it to hedge voucher exposure

## VOUCHERS

Key point:

- the real Round 3 edge is likely in pricing the voucher surface relative to the underlying

The near-the-money strikes have a stable implied-vol range around `0.22-0.24`, with a steeper smile for far OTM strikes.

Current round `TTE = 5d`, so the fair should be based on:

- live Velvetfruit fair
- strike-specific volatility prior
- one day less expiry than the last historical sample day

## Practical Trading Direction

1. `HYDROGEL_PACK`
   - anchor-style market making
   - passive first
   - use imbalance and microprice to skew quotes

2. `VELVETFRUIT_EXTRACT`
   - light market making around a rolling fair
   - include voucher-delta hedge pressure in the target position

3. `VEV_*`
   - price by option surface, not individually
   - focus on `5000-5500`
   - trade only clear deviations vs the surface
   - optionally hedge a portion of net option delta in the underlying
