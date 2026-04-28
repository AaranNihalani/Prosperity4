# VELVETFRUIT_EXTRACT Signal Sweep

Ranked common signals against future returns using Round 0 sample data.
Score is a blended metric from rank correlation, tail-bucket return spread, and consistency across days.

## Quick Read

Top-ranked signals on this sample:
- `imbalance`: score `33.9`, Spearman `-0.158`, tail spread `-1.106`
- `book_pressure`: score `33.9`, Spearman `-0.158`, tail spread `-1.106`
- `micro_gap`: score `29.0`, Spearman `0.116`, tail spread `0.549`
- `fair_value_delta`: score `29.0`, Spearman `0.116`, tail spread `0.549`
- `signed_flow_proxy`: score `27.5`, Spearman `0.056`, tail spread `0.939`

`RSI14` ranks at score `21.6` for `future_ret_5`: useful, but not dominant.
`ATR14` ranks at score `13.5` for `future_ret_5`: weak as a standalone directional signal.

## Top Signals: Next Step

| signal            | target       |   samples |       corr |   tail_spread |   consistency |   score |
|:------------------|:-------------|----------:|-----------:|--------------:|--------------:|--------:|
| imbalance         | future_ret_1 |     29997 | -0.29405   |     -1.17304  |      0.989624 | 41.8304 |
| book_pressure     | future_ret_1 |     29997 | -0.293808  |     -1.17304  |      0.989665 | 41.8179 |
| micro_gap         | future_ret_1 |     29997 |  0.232837  |      0.566538 |      0.998796 | 35.6146 |
| fair_value_delta  | future_ret_1 |     29997 |  0.232837  |      0.566538 |      0.998796 | 35.6146 |
| ret1              | future_ret_1 |     29997 | -0.130427  |     -0.470357 |      0.994099 | 29.4072 |
| signed_flow_proxy | future_ret_1 |     29997 |  0.0936689 |      0.876008 |      0.988596 | 29.3038 |
| ret2              | future_ret_1 |     29997 | -0.100776  |     -0.300707 |      0.988564 | 26.8175 |
| ret3              | future_ret_1 |     29997 | -0.0851488 |     -0.343256 |      0.989449 | 26.1884 |
| rsi7              | future_ret_1 |     29997 | -0.0737789 |     -0.264333 |      0.989217 | 25.1638 |
| ret5              | future_ret_1 |     29997 | -0.0685948 |     -0.241371 |      0.989059 | 24.7607 |
| breakout_up_20    | future_ret_1 |     29985 | -0.0625741 |     -0.234546 |      0.986987 | 24.354  |
| zscore            | future_ret_1 |     29997 | -0.0616306 |     -0.241833 |      0.987663 | 24.3521 |

## Top Signals: future_ret_5

| signal            | target       |   samples |       corr |   tail_spread |   consistency |   score |
|:------------------|:-------------|----------:|-----------:|--------------:|--------------:|--------:|
| imbalance         | future_ret_5 |     29985 | -0.158147  |     -1.10556  |      0.983434 | 33.8946 |
| book_pressure     | future_ret_5 |     29985 | -0.157893  |     -1.10556  |      0.983616 | 33.8842 |
| micro_gap         | future_ret_5 |     29985 |  0.115645  |      0.549099 |      0.995837 | 29.0227 |
| fair_value_delta  | future_ret_5 |     29985 |  0.115645  |      0.549099 |      0.995837 | 29.0227 |
| signed_flow_proxy | future_ret_5 |     29985 |  0.0556857 |      0.938971 |      0.988692 | 27.5314 |
| ret1              | future_ret_5 |     29985 | -0.071527  |     -0.431601 |      0.997149 | 26.035  |
| ret2              | future_ret_5 |     29985 | -0.0584818 |     -0.325621 |      0.990565 | 24.6559 |
| ret3              | future_ret_5 |     29985 | -0.0525543 |     -0.388588 |      0.991045 | 24.6543 |
| ret5              | future_ret_5 |     29985 | -0.0433813 |     -0.279444 |      0.985452 | 23.4922 |
| rsi7              | future_ret_5 |     29985 | -0.0391829 |     -0.256545 |      0.98692  | 23.1762 |
| breakout_up_20    | future_ret_5 |     29973 | -0.0350787 |     -0.287044 |      0.980034 | 22.9652 |
| imbalance_x_gap   | future_ret_5 |     29985 |  0.0255074 |      0.357523 |      0.985305 | 22.8966 |

## Strongest Tail Effects: future_ret_5

| signal            |   low_bucket_mean |   high_bucket_mean |   bucket_spread |
|:------------------|------------------:|-------------------:|----------------:|
| book_pressure     |        0.0493675  |          -1.05619  |       -1.10556  |
| imbalance         |        0.0493675  |          -1.05619  |       -1.10556  |
| signed_flow_proxy |       -0.00814139 |           0.93083  |        0.938971 |
| micro_gap         |       -0.277889   |           0.271211 |        0.549099 |
| fair_value_delta  |       -0.277889   |           0.271211 |        0.549099 |
| ret1              |        0.217617   |          -0.213984 |       -0.431601 |
| ret3              |        0.21972    |          -0.168868 |       -0.388588 |
| imbalance_x_gap   |       -0.0110517  |           0.346472 |        0.357523 |
| ret2              |        0.160293   |          -0.165329 |       -0.325621 |
| breakout_up_20    |        0.147648   |          -0.139396 |       -0.287044 |
| ret5              |        0.139767   |          -0.139677 |       -0.279444 |
| trade_rate_delta  |       -0.00435844 |           0.272797 |        0.277155 |
