# Round 4 Findings

## What changed in the data

- Historical trade data now includes `buyer` and `seller` IDs.
- The named counterparties cluster into a few repeated behaviors rather than a single uniform flow.
- The voucher strip is materially better modeled as standard calls on `VELVETFRUIT_EXTRACT` than as a hand-fit extrinsic ladder.

## Reliable counterparty signals

- `Mark 67` buying `VELVETFRUIT_EXTRACT` was the clearest bullish signal.
- `Mark 49` buying `VELVETFRUIT_EXTRACT` was the clearest bearish signal.
- `Mark 14` and `Mark 38` on `HYDROGEL_PACK` were useful as a directional pair, with opposite buyer-side effects.
- The very far voucher strikes were mostly low-signal liquidity flow.

## Voucher surface

- The visible mids fit Black-Scholes calls on Velvetfruit with an implied volatility around `0.18` to `0.19`.
- A flat `0.185`-style vol anchor is close enough to the observed surface to be a better baseline than the Round 3 ladder heuristic.
- The 4000 to 5500 strikes are tradeable if quoted conservatively.
- `VEV_6000` and `VEV_6500` are close to noise and are not worth forcing.

## Strategy posture

- Keep the Hydrogel and Velvetfruit book centered on fair value plus small counterparty adjustments.
- Use the BS voucher model to keep option delta and quoting consistent across the strip.
- Avoid exact path templates or one-off timestamp tricks.
