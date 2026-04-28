# Run 369631 Deep Analysis

## Scorecard

- `365348`: `-35033.30`
- `366881`: `-398.51`
- `369039`: `-398.51`
- `369143`: `-398.51`
- `369631`: `-998.44`

The last three runs are effectively the same trader family. `369631` is worse than `366881` mainly because `VELVETFRUIT_EXTRACT` lost more.

## Product Breakdown

`369631` final PnL:

- `HYDROGEL_PACK`: `+922.63`
- `VELVETFRUIT_EXTRACT`: `-1111.77`
- `VEV_5000`: `-2.00`
- `VEV_5100`: `+84.56`
- `VEV_5200`: `-875.75`
- `VEV_5300`: `+41.08`
- `VEV_5400`: `-50.98`
- `VEV_5500`: `-6.21`

The losses are still concentrated, not broad:

1. `VELVETFRUIT_EXTRACT`
2. `VEV_5200`
3. small residual losses in `VEV_5400` / `VEV_5500`

## What We Were Missing

### 1. Hydrogel Is Not A Big Directional Edge

Hydrogel does have alpha, but it is **microstructure alpha**, not robust directional alpha.

Across all three sample days:

- `micro_gap` is consistently positive against future returns
- `ret1`, `ret2`, and `z20` are consistently mean-reverting

But simple directional holding rules are not stable:

- long-dip Hydrogel can work on one day and fail badly on another
- short-rip Hydrogel can also work on one day and fail badly on another

Conclusion:

- Hydrogel should stay an execution / spread-capture product
- it is not where the `50k+` round outcome comes from

### 2. Velvetfruit Is The Regime Key

`VELVETFRUIT_EXTRACT` is not the largest standalone alpha source, but it is the most useful **regime discriminator** for the vouchers.

Sample fact:

- after the first `20` ticks:
  - Day 0: `-2.5` from open, final day negative
  - Day 1: `+6.5` from open, final day positive
  - Day 2: `+1.0` from open, final day positive

This is the cleanest cross-day regime separation found so far.

### 3. The Core Voucher Alpha Is Real

If the Velvetfruit regime is positive after the first `20` ticks, then buying dips in the core strip is very strong on the sample set.

Sample totals for a simple strategy:

- only trade if `VELVETFRUIT_EXTRACT(20) > open`
- buy when voucher mid is at least `10` below its open
- hold to close

Results:

- `VEV_5000` + `VEV_5100` + `VEV_5200`: about `41.1k`
- add `VEV_5300`: about `48.9k`
- add `VEV_5400`: about `52.2k`

This is the first sample-backed route to `50k+`.

### 4. But `VEV_5200` Is Still Special

Relative to its neighbors, `VEV_5200` is often slightly **rich**, not cheap.

Using a ladder fair from `VEV_5100` and `VEV_5300`:

- Day 0 residual mean: `+0.47`
- Day 1 residual mean: `+0.68`
- Day 2 residual mean: `-0.35`

And on all three sample days:

- rich `VEV_5200` residuals tend to be followed by negative future returns
- cheap `VEV_5200` residuals tend to be followed by positive future returns

That matches the persistent live loss: we have been over-owning `VEV_5200` without enough residual discipline.

## Why We Are Still Losing

The current trader is mixing two ideas:

1. live ladder-relative-value
2. positive-regime call dip buying

The structural problem is:

- the regime overlay is not yet strong enough in the best names
- but it still leaves the underlying hedge and `VEV_5200` residual exposure alive

That produces:

- too little upside capture in the strip
- too much drag from `VELVETFRUIT_EXTRACT`
- persistent leakage in `VEV_5200`

## Highest-Confidence Alpha By Product

### Hydrogel

- keep as passive-first microstructure market making
- do not expect it to carry the round

### Velvetfruit Extract

- use as regime signal
- keep hedge small
- do not let it dominate the book

### VEV_5000

- strongest robust directional alpha under positive regime
- also responds well to smile/lattice cheapness

### VEV_5100

- similar to `VEV_5000`, slightly weaker but still strong

### VEV_5200

- has directional upside under positive regime
- but also has the clearest “rich-to-neighbors” mean reversion
- must be owned selectively, not mechanically

### VEV_5300

- useful additive alpha in bullish regime
- less strong than 5000–5200 but still worthwhile

### VEV_5400 / VEV_5500

- too tight-spread and too dangerous to short
- small long-only participation is acceptable
- should not be core risk

## Practical Next Direction

The next trader should:

1. keep Hydrogel unchanged in style
2. reduce Velvetfruit hedge further
3. use early Velvetfruit sign as regime gate
4. allocate voucher risk asymmetrically:
   - largest in `VEV_5000`
   - next in `VEV_5100`
   - selective in `VEV_5200`
   - smaller in `VEV_5300`
5. add a `VEV_5200` residual filter so it is only bought when actually cheap to neighbors

That is the most defensible way to extract the missing alpha without hard-coding one path.
