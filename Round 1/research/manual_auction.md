# Round 1 Manual Auction

This note solves the one-shot exchange auction from the published stale books.

## Clearing rule reminder

- The auction picks the single clearing price that maximizes traded volume.
- If multiple clearing prices produce the same traded volume, the higher price wins.
- We are last in line at any price level we join.
- Profit comes from auction execution followed by guaranteed buyback:
  - `DRYLAND_FLAX`: buyback at `30`
  - `EMBER_MUSHROOM`: buyback at `20`, with total fees `0.10` per unit traded

## Recommended Orders

### DRYLAND_FLAX

- Order: `Buy 9,999 @ 30`

Expected result:

- Clearing price: `29`
- Expected execution: `9,999`
- Profit per unit: `30 - 29 = 1`
- Expected profit: `9,999`

Why:

- Buying less than `10,000` at `30` improves priority enough to get filled at the `29` clearing price.
- Pushing to `10,000` or more would force the clearing price up to `30`, which kills the edge.
- Compared with `Buy 30,000 @ 29`, this is better:
  - `30,000 @ 29` only fills `5,000` because the existing `30` bid and existing `29` queue sit ahead of us.
  - `9,999 @ 30` fills `9,999`.

### EMBER_MUSHROOM

- Order: `Buy 19,999 @ 20`

Expected result:

- Clearing price: `16`
- Expected execution: `19,999`
- Net resale value after fees: `19.9`
- Profit per unit: `19.9 - 16 = 3.9`
- Expected profit: about `77,996.1`

Why:

- This is the best trade-off between clearing price and executed size in the stale book.
- It pushes the auction from the natural `15` clearing price up to `16`, where margin is still very strong.
- Compared with `Buy 4,999 @ 16`, this is much better:
  - `4,999 @ 16` clears at `15` and earns about `24,495.1`
  - `19,999 @ 20` clears at `16` and earns about `77,996.1`
- Above `19,999`, the clearing price starts moving further up and the extra size stops being worth it.

## Total Expected Manual Profit

- `DRYLAND_FLAX`: `9,999`
- `EMBER_MUSHROOM`: about `77,996.1`
- Total: about `87,995.1`

## Submission Values

- Dryland Flax: `Buy`, price `30`, volume `9999`
- Ember Mushroom: `Buy`, price `20`, volume `19999`
