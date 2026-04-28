# ASH_COATED_OSMIUM Signal Sweep

Ranked common signals against future returns using Round 0 sample data.
Score is a blended metric from rank correlation, tail-bucket return spread, and consistency across days.

## Quick Read

Top-ranked signals on this sample:
- `rsi7`: score `70.0`, Spearman `-0.458`, tail spread `-90.261`
- `zscore`: score `70.0`, Spearman `-0.458`, tail spread `-91.864`
- `rsi14`: score `68.8`, Spearman `-0.437`, tail spread `-88.356`
- `rsi14_centered`: score `68.8`, Spearman `-0.437`, tail spread `-88.356`
- `zscore_x_atr`: score `68.3`, Spearman `-0.426`, tail spread `-9.995`

`RSI14` ranks at score `68.8` for `future_ret_5`: useful, but not dominant.
`ATR14` ranks at score `28.2` for `future_ret_5`: weak as a standalone directional signal.

## Top Signals: Next Step

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| zscore           | future_ret_1 |     29997 | -0.482303 |     -88.5116  |      0.991238 | 71.3514 |
| rsi7             | future_ret_1 |     29997 | -0.480104 |     -90.1783  |      0.994134 | 71.2884 |
| micro_gap        | future_ret_1 |     29997 |  0.46357  |     -15.7997  |      0.993003 | 70.3564 |
| fair_value_delta | future_ret_1 |     29997 |  0.46357  |     -15.7997  |      0.993003 | 70.3564 |
| rsi14            | future_ret_1 |     29997 | -0.458896 |     -91.6606  |      0.992601 | 70.0913 |
| rsi14_centered   | future_ret_1 |     29997 | -0.458896 |     -91.6606  |      0.992601 | 70.0913 |
| zscore_x_atr     | future_ret_1 |     29997 | -0.45006  |      -8.37358 |      0.990611 | 69.5655 |
| ret1             | future_ret_1 |     29997 | -0.446805 |     -84.0557  |      0.99607  | 69.4956 |
| ret2             | future_ret_1 |     29997 | -0.437742 |     -81.624   |      0.995844 | 68.9927 |
| rsi21            | future_ret_1 |     29997 | -0.438613 |     -94.82    |      0.991608 | 68.9558 |
| ret3             | future_ret_1 |     29997 | -0.430752 |     -77.0175  |      0.993253 | 68.5564 |
| ret5             | future_ret_1 |     29997 | -0.424054 |     -79.6412  |      0.987017 | 68.0633 |

## Top Signals: future_ret_5

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| rsi7             | future_ret_5 |     29985 | -0.458025 |     -90.2611  |      0.992453 | 70.0405 |
| zscore           | future_ret_5 |     29985 | -0.45843  |     -91.8637  |      0.989881 | 70.0113 |
| rsi14            | future_ret_5 |     29985 | -0.436838 |     -88.3563  |      0.990299 | 68.8321 |
| rsi14_centered   | future_ret_5 |     29985 | -0.436838 |     -88.3563  |      0.990299 | 68.8321 |
| zscore_x_atr     | future_ret_5 |     29985 | -0.425948 |      -9.99483 |      0.991346 | 68.254  |
| ret2             | future_ret_5 |     29985 | -0.421073 |     -74.4083  |      0.998106 | 68.1211 |
| ret1             | future_ret_5 |     29985 | -0.422905 |     -82.5351  |      0.993057 | 68.1209 |
| micro_gap        | future_ret_5 |     29985 |  0.418435 |     -18.3714  |      0.990289 | 67.8197 |
| fair_value_delta | future_ret_5 |     29985 |  0.418435 |     -18.3714  |      0.990289 | 67.8197 |
| rsi21            | future_ret_5 |     29985 | -0.418162 |     -93.1542  |      0.988637 | 67.7717 |
| ret3             | future_ret_5 |     29985 | -0.41631  |     -71.614   |      0.989292 | 67.6829 |
| ret5             | future_ret_5 |     29985 | -0.405038 |     -84.3848  |      0.990135 | 67.0798 |

## Strongest Tail Effects: future_ret_5

| signal           |   low_bucket_mean |   high_bucket_mean |   bucket_spread |
|:-----------------|------------------:|-------------------:|----------------:|
| ema_gap          |           76.5328 |           -22.6918 |        -99.2246 |
| rsi21            |           70.6288 |           -22.5254 |        -93.1542 |
| zscore           |           70.9436 |           -20.92   |        -91.8637 |
| rsi7             |           72.6041 |           -17.657  |        -90.2611 |
| rsi14_centered   |           69.1071 |           -19.2492 |        -88.3563 |
| rsi14            |           69.1071 |           -19.2492 |        -88.3563 |
| slow_gap         |           67.4137 |           -18.6368 |        -86.0505 |
| breakout_down_20 |           69.076  |           -15.7488 |        -84.8248 |
| ret5             |           63.0802 |           -21.3046 |        -84.3848 |
| ret1             |           59.9135 |           -22.6216 |        -82.5351 |
| vol_z            |          -14.9772 |            61.7307 |         76.7079 |
| momentum         |           50.2736 |           -24.2491 |        -74.5227 |
