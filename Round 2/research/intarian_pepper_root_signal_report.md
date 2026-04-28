# INTARIAN_PEPPER_ROOT Signal Sweep

Ranked common signals against future returns using Round 0 sample data.
Score is a blended metric from rank correlation, tail-bucket return spread, and consistency across days.

## Quick Read

Top-ranked signals on this sample:
- `zscore`: score `75.1`, Spearman `-0.549`, tail spread `-97.584`
- `rsi7`: score `73.8`, Spearman `-0.525`, tail spread `-97.305`
- `rsi14`: score `73.3`, Spearman `-0.516`, tail spread `-103.149`
- `rsi14_centered`: score `73.3`, Spearman `-0.516`, tail spread `-103.149`
- `zscore_x_atr`: score `73.0`, Spearman `-0.510`, tail spread `-99.830`

`RSI14` ranks at score `73.3` for `future_ret_5`: useful, but not dominant.
`ATR14` ranks at score `14.5` for `future_ret_5`: weak as a standalone directional signal.

## Top Signals: Next Step

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| zscore           | future_ret_1 |     29997 | -0.533208 |      -95.5723 |      0.993494 | 74.1963 |
| rsi7             | future_ret_1 |     29997 | -0.506529 |      -97.2309 |      0.990146 | 72.662  |
| rsi14            | future_ret_1 |     29997 | -0.499307 |      -93.2925 |      0.991946 | 72.3008 |
| rsi14_centered   | future_ret_1 |     29997 | -0.499307 |      -93.2925 |      0.991946 | 72.3008 |
| zscore_x_atr     | future_ret_1 |     29997 | -0.492249 |      -95.7462 |      0.989545 | 71.8646 |
| micro_gap        | future_ret_1 |     29997 |  0.472009 |      -31.8602 |      0.993276 | 70.826  |
| fair_value_delta | future_ret_1 |     29997 |  0.472009 |      -31.8602 |      0.993276 | 70.826  |
| rsi21            | future_ret_1 |     29997 | -0.471263 |      -86.6496 |      0.987782 | 70.6751 |
| ret5             | future_ret_1 |     29997 | -0.452958 |      -66.3916 |      0.995815 | 69.829  |
| momentum         | future_ret_1 |     29997 | -0.450409 |      -70.3975 |      0.992894 | 69.6304 |
| ret3             | future_ret_1 |     29997 | -0.44726  |      -95.3255 |      0.985925 | 69.3178 |
| ret2             | future_ret_1 |     29997 | -0.442582 |      -82.355  |      0.993219 | 69.2064 |

## Top Signals: future_ret_5

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| zscore           | future_ret_5 |     29985 | -0.549456 |      -97.5836 |      0.996246 | 75.145  |
| rsi7             | future_ret_5 |     29985 | -0.525044 |      -97.3046 |      0.995106 | 73.7795 |
| rsi14            | future_ret_5 |     29985 | -0.515713 |     -103.149  |      0.999005 | 73.3443 |
| rsi14_centered   | future_ret_5 |     29985 | -0.515713 |     -103.149  |      0.999005 | 73.3443 |
| zscore_x_atr     | future_ret_5 |     29985 | -0.509798 |      -99.8297 |      0.997632 | 72.9915 |
| ret5             | future_ret_5 |     29985 | -0.486897 |      -83.1368 |      0.993947 | 71.6583 |
| momentum         | future_ret_5 |     29985 | -0.487213 |      -91.3486 |      0.990043 | 71.5976 |
| rsi21            | future_ret_5 |     29985 | -0.484775 |      -97.0181 |      0.994667 | 71.556  |
| micro_gap        | future_ret_5 |     29985 |  0.472666 |      -27.9645 |      0.992354 | 70.8437 |
| fair_value_delta | future_ret_5 |     29985 |  0.472666 |      -27.9645 |      0.992354 | 70.8437 |
| ret3             | future_ret_5 |     29985 | -0.468584 |      -87.8011 |      0.995678 | 70.6857 |
| ret2             | future_ret_5 |     29985 | -0.46439  |      -81.9636 |      0.992867 | 70.3988 |

## Strongest Tail Effects: future_ret_5

| signal           |   low_bucket_mean |   high_bucket_mean |   bucket_spread |
|:-----------------|------------------:|-------------------:|----------------:|
| ema_gap          |           84.1648 |           -24.0355 |       -108.2    |
| rsi14_centered   |           80.4112 |           -22.7378 |       -103.149  |
| rsi14            |           80.4112 |           -22.7378 |       -103.149  |
| zscore_x_atr     |           76.7024 |           -23.1273 |        -99.8297 |
| zscore           |           76.7195 |           -20.8641 |        -97.5836 |
| rsi7             |           80.5222 |           -16.7824 |        -97.3046 |
| rsi21            |           80.5349 |           -16.4832 |        -97.0181 |
| volatility       |          -12.0389 |            81.3905 |         93.4295 |
| breakout_up_20   |           77.8965 |           -13.4673 |        -91.3638 |
| momentum         |           61.816  |           -29.5327 |        -91.3486 |
| slow_gap         |           76.5339 |           -14.3143 |        -90.8483 |
| breakout_down_20 |           72.6716 |           -16.4113 |        -89.0829 |
