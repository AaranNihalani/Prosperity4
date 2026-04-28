# ASH_COATED_OSMIUM Signal Sweep

Ranked common signals against future returns using Round 0 sample data.
Score is a blended metric from rank correlation, tail-bucket return spread, and consistency across days.

## Quick Read

Top-ranked signals on this sample:
- `zscore`: score `70.2`, Spearman `-0.461`, tail spread `-98.482`
- `rsi7`: score `70.1`, Spearman `-0.460`, tail spread `-91.805`
- `rsi14`: score `68.9`, Spearman `-0.439`, tail spread `-89.953`
- `rsi14_centered`: score `68.9`, Spearman `-0.439`, tail spread `-89.965`
- `micro_gap`: score `68.2`, Spearman `0.426`, tail spread `-25.651`

`RSI14` ranks at score `68.9` for `future_ret_5`: useful, but not dominant.
`ATR14` ranks at score `14.7` for `future_ret_5`: weak as a standalone directional signal.

## Top Signals: Next Step

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| zscore           | future_ret_1 |     29997 | -0.478273 |     -95.0245  |      0.991873 | 71.1425 |
| rsi7             | future_ret_1 |     29997 | -0.478264 |     -94.994   |      0.989101 | 71.0866 |
| micro_gap        | future_ret_1 |     29997 |  0.468129 |     -23.1209  |      0.989312 | 70.5333 |
| fair_value_delta | future_ret_1 |     29997 |  0.468129 |     -23.1209  |      0.989312 | 70.5333 |
| rsi14            | future_ret_1 |     29997 | -0.453048 |     -86.4597  |      0.987447 | 69.6666 |
| rsi14_centered   | future_ret_1 |     29997 | -0.453048 |     -86.4597  |      0.987447 | 69.6666 |
| ret1             | future_ret_1 |     29997 | -0.444537 |     -91.8356  |      0.986496 | 69.1795 |
| ret2             | future_ret_1 |     29997 | -0.438508 |     -80.9831  |      0.999128 | 69.1005 |
| ret3             | future_ret_1 |     29997 | -0.434167 |     -84.0009  |      0.994924 | 68.7777 |
| zscore_x_atr     | future_ret_1 |     29997 | -0.444315 |      -4.86092 |      0.985004 | 68.442  |
| rsi21            | future_ret_1 |     29997 | -0.429739 |     -87.9553  |      0.985353 | 68.3427 |
| ret5             | future_ret_1 |     29997 | -0.422638 |     -86.4711  |      0.991489 | 68.0749 |

## Top Signals: future_ret_5

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| zscore           | future_ret_5 |     29985 | -0.461473 |      -98.4819 |      0.992041 | 70.2218 |
| rsi7             | future_ret_5 |     29985 | -0.460086 |      -91.8051 |      0.991843 | 70.1416 |
| rsi14            | future_ret_5 |     29985 | -0.439448 |      -89.9527 |      0.988491 | 68.9395 |
| rsi14_centered   | future_ret_5 |     29985 | -0.439448 |      -89.9654 |      0.988491 | 68.9395 |
| micro_gap        | future_ret_5 |     29985 |  0.425754 |      -25.6507 |      0.991305 | 68.2426 |
| fair_value_delta | future_ret_5 |     29985 |  0.425754 |      -25.6507 |      0.991305 | 68.2426 |
| ret2             | future_ret_5 |     29985 | -0.424462 |      -76.7556 |      0.991569 | 68.1768 |
| ret1             | future_ret_5 |     29985 | -0.417716 |      -75.6213 |      0.993487 | 67.8441 |
| ret3             | future_ret_5 |     29985 | -0.412157 |      -75.8361 |      0.99816  | 67.6318 |
| rsi21            | future_ret_5 |     29985 | -0.416558 |      -88.082  |      0.985969 | 67.6301 |
| ret5             | future_ret_5 |     29985 | -0.402507 |      -74.7541 |      0.994627 | 67.0305 |
| momentum         | future_ret_5 |     29985 | -0.36401  |      -71.9464 |      0.99548  | 64.9302 |

## Strongest Tail Effects: future_ret_5

| signal           |   low_bucket_mean |   high_bucket_mean |   bucket_spread |
|:-----------------|------------------:|-------------------:|----------------:|
| zscore           |           77.6101 |           -20.8718 |        -98.4819 |
| rsi7             |           75.8817 |           -15.9234 |        -91.8051 |
| rsi14_centered   |           74.0723 |           -15.8931 |        -89.9654 |
| rsi14            |           74.0596 |           -15.8931 |        -89.9527 |
| rsi21            |           72.2943 |           -15.7877 |        -88.082  |
| slow_gap         |           72.4207 |           -15.1981 |        -87.6188 |
| breakout_down_20 |           63.0396 |           -19.3997 |        -82.4393 |
| volatility       |          -11.6286 |            69.9986 |         81.6272 |
| vol_z            |          -11.6931 |            66.7218 |         78.4149 |
| ema_gap          |           61.5399 |           -15.9045 |        -77.4445 |
| ret2             |           60.3387 |           -16.4169 |        -76.7556 |
| ret3             |           60.0835 |           -15.7526 |        -75.8361 |
