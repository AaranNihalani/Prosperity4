# INTARIAN_PEPPER_ROOT Signal Sweep

Ranked common signals against future returns using Round 0 sample data.
Score is a blended metric from rank correlation, tail-bucket return spread, and consistency across days.

## Quick Read

Top-ranked signals on this sample:
- `zscore`: score `74.7`, Spearman `-0.541`, tail spread `-106.200`
- `rsi7`: score `73.3`, Spearman `-0.516`, tail spread `-103.543`
- `rsi14`: score `72.6`, Spearman `-0.504`, tail spread `-101.424`
- `rsi14_centered`: score `72.6`, Spearman `-0.504`, tail spread `-101.424`
- `zscore_x_atr`: score `72.2`, Spearman `-0.498`, tail spread `-100.082`

`RSI14` ranks at score `72.6` for `future_ret_5`: useful, but not dominant.
`ATR14` ranks at score `45.3` for `future_ret_5`: weak as a standalone directional signal.

## Top Signals: Next Step

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| zscore           | future_ret_1 |     29997 | -0.529059 |     -114.653  |      0.995573 | 74.0097 |
| rsi7             | future_ret_1 |     29997 | -0.505924 |     -104.973  |      0.996417 | 72.7542 |
| rsi14            | future_ret_1 |     29997 | -0.497782 |     -108.373  |      0.998249 | 72.343  |
| rsi14_centered   | future_ret_1 |     29997 | -0.497782 |     -108.373  |      0.998249 | 72.343  |
| zscore_x_atr     | future_ret_1 |     29997 | -0.48454  |     -114.276  |      0.996755 | 71.5848 |
| micro_gap        | future_ret_1 |     29997 |  0.473034 |      -19.2359 |      0.991848 | 70.8538 |
| fair_value_delta | future_ret_1 |     29997 |  0.473034 |      -19.2359 |      0.991848 | 70.8538 |
| rsi21            | future_ret_1 |     29997 | -0.4619   |     -112.12   |      0.996804 | 70.3406 |
| momentum         | future_ret_1 |     29997 | -0.456082 |      -96.4728 |      0.991577 | 69.9161 |
| ret3             | future_ret_1 |     29997 | -0.44789  |      -83.602  |      0.995849 | 69.551  |
| ret5             | future_ret_1 |     29997 | -0.447365 |      -92.9646 |      0.992871 | 69.4625 |
| ret2             | future_ret_1 |     29997 | -0.444158 |     -119.387  |      0.998493 | 69.3986 |

## Top Signals: future_ret_5

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| zscore           | future_ret_5 |     29985 | -0.540849 |     -106.2    |      0.9972   | 74.6907 |
| rsi7             | future_ret_5 |     29985 | -0.516323 |     -103.543  |      0.993682 | 73.2714 |
| rsi14            | future_ret_5 |     29985 | -0.504011 |     -101.424  |      0.995469 | 72.63   |
| rsi14_centered   | future_ret_5 |     29985 | -0.504011 |     -101.424  |      0.995469 | 72.63   |
| zscore_x_atr     | future_ret_5 |     29985 | -0.497904 |     -100.082  |      0.991758 | 72.2199 |
| ret5             | future_ret_5 |     29985 | -0.485103 |      -99.5218 |      0.995036 | 71.5814 |
| momentum         | future_ret_5 |     29985 | -0.48465  |     -104.146  |      0.990403 | 71.4638 |
| micro_gap        | future_ret_5 |     29985 |  0.467129 |      -29.1626 |      0.9952   | 70.5961 |
| fair_value_delta | future_ret_5 |     29985 |  0.467129 |      -29.1626 |      0.9952   | 70.5961 |
| rsi21            | future_ret_5 |     29985 | -0.465435 |     -103.663  |      0.994347 | 70.4859 |
| ret3             | future_ret_5 |     29985 | -0.462507 |      -81.2294 |      0.992931 | 70.2965 |
| ret2             | future_ret_5 |     29985 | -0.460934 |      -90.4647 |      0.995446 | 70.2603 |

## Strongest Tail Effects: future_ret_5

| signal         |   low_bucket_mean |   high_bucket_mean |   bucket_spread |
|:---------------|------------------:|-------------------:|----------------:|
| zscore         |           85.4227 |           -20.7776 |       -106.2    |
| ema_gap        |           88.091  |           -17.0658 |       -105.157  |
| momentum       |           72.1994 |           -31.9469 |       -104.146  |
| rsi21          |           83.2624 |           -20.4004 |       -103.663  |
| rsi7           |           82.9503 |           -20.593  |       -103.543  |
| rsi14          |           84.8791 |           -16.5454 |       -101.424  |
| rsi14_centered |           84.8791 |           -16.5454 |       -101.424  |
| slow_gap       |           84.9762 |           -16.0224 |       -100.999  |
| zscore_x_atr   |           83.3077 |           -16.7748 |       -100.082  |
| ret5           |           72.2127 |           -27.3091 |        -99.5218 |
| volatility     |          -14.4185 |            76.727  |         91.1455 |
| breakout_up_20 |           77.4796 |           -13.037  |        -90.5166 |
