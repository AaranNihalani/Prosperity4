# TOMATOES Signal Sweep

Ranked common signals against future returns using Round 0 sample data.
Score is a blended metric from rank correlation, tail-bucket return spread, and consistency across days.

## Quick Read

Top-ranked signals on this sample:
- `imbalance`: score `57.1`, Spearman `-0.396`, tail spread `-3.073`
- `book_pressure`: score `57.1`, Spearman `-0.395`, tail spread `-3.073`
- `micro_gap`: score `40.2`, Spearman `0.202`, tail spread `1.835`
- `fair_value_delta`: score `40.2`, Spearman `0.202`, tail spread `1.835`
- `ret3`: score `36.7`, Spearman `-0.187`, tail spread `-1.332`

`RSI14` ranks at score `34.3` for `future_ret_5`: useful, but not dominant.
`ATR14` ranks at score `21.0` for `future_ret_5`: weak as a standalone directional signal.

## Top Signals: Next Step

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| imbalance        | future_ret_1 |     19998 | -0.420534 |      -3.03113 |      0.990143 | 58.0879 |
| book_pressure    | future_ret_1 |     19998 | -0.420434 |      -3.03113 |      0.990138 | 58.0823 |
| micro_gap        | future_ret_1 |     19998 |  0.220891 |       1.74956 |      0.995694 | 40.8106 |
| fair_value_delta | future_ret_1 |     19998 |  0.220891 |       1.74956 |      0.995694 | 40.8106 |
| ret1             | future_ret_1 |     19998 | -0.213776 |      -1.15227 |      0.997259 | 37.4642 |
| ret2             | future_ret_1 |     19998 | -0.203626 |      -1.14419 |      0.997516 | 36.8707 |
| ret3             | future_ret_1 |     19998 | -0.190829 |      -1.24238 |      0.989173 | 36.4909 |
| rsi7             | future_ret_1 |     19998 | -0.189746 |      -1.10138 |      0.990433 | 35.7516 |
| slow_gap         | future_ret_1 |     19998 | -0.190718 |      -1.07888 |      0.987464 | 35.6331 |
| zscore           | future_ret_1 |     19998 | -0.188529 |      -1.02075 |      0.987503 | 35.2229 |
| zscore_x_atr     | future_ret_1 |     19998 | -0.186456 |      -1.01513 |      0.987597 | 35.0827 |
| ret5             | future_ret_1 |     19998 | -0.18794  |      -0.96244 |      0.986056 | 34.87   |

## Top Signals: future_ret_5

| signal           | target       |   samples |      corr |   tail_spread |   consistency |   score |
|:-----------------|:-------------|----------:|----------:|--------------:|--------------:|--------:|
| imbalance        | future_ret_5 |     19990 | -0.395587 |      -3.07274 |      0.998563 | 57.0922 |
| book_pressure    | future_ret_5 |     19990 | -0.395488 |      -3.07274 |      0.998505 | 57.0856 |
| micro_gap        | future_ret_5 |     19990 |  0.201859 |       1.83482 |      0.997114 | 40.2186 |
| fair_value_delta | future_ret_5 |     19990 |  0.201859 |       1.83482 |      0.997114 | 40.2186 |
| ret3             | future_ret_5 |     19990 | -0.186787 |      -1.33235 |      0.985865 | 36.6524 |
| ret1             | future_ret_5 |     19990 | -0.186302 |      -1.17739 |      0.97959  | 35.7253 |
| ret2             | future_ret_5 |     19990 | -0.181497 |      -1.18031 |      0.990111 | 35.6861 |
| rsi7             | future_ret_5 |     19990 | -0.180809 |      -1.19709 |      0.981124 | 35.5524 |
| ret5             | future_ret_5 |     19990 | -0.187151 |      -1.05585 |      0.981535 | 35.2032 |
| slow_gap         | future_ret_5 |     19990 | -0.179426 |      -1.13582 |      0.977548 | 35.0985 |
| zscore           | future_ret_5 |     19990 | -0.17962  |      -1.09617 |      0.976364 | 34.8872 |
| zscore_x_atr     | future_ret_5 |     19990 | -0.177826 |      -1.09292 |      0.976695 | 34.779  |

## Strongest Tail Effects: future_ret_5

| signal            |   low_bucket_mean |   high_bucket_mean |   bucket_spread |
|:------------------|------------------:|-------------------:|----------------:|
| imbalance         |         0.0998184 |          -2.97292  |        -3.07274 |
| book_pressure     |         0.0998184 |          -2.97292  |        -3.07274 |
| fair_value_delta  |        -0.0706086 |           1.76421  |         1.83482 |
| micro_gap         |        -0.0706086 |           1.76421  |         1.83482 |
| signed_flow_proxy |        -0.0134797 |           1.52941  |         1.54289 |
| ret3              |         0.501022  |          -0.831332 |        -1.33235 |
| rsi7              |         0.611403  |          -0.585689 |        -1.19709 |
| ret2              |         0.607882  |          -0.572427 |        -1.18031 |
| ret1              |         0.35365   |          -0.823737 |        -1.17739 |
| breakout_up_20    |         0.49183   |          -0.680306 |        -1.17214 |
| slow_gap          |         0.574287  |          -0.561531 |        -1.13582 |
| zscore            |         0.577039  |          -0.519135 |        -1.09617 |
