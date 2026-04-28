# HYDROGEL_PACK Signal Sweep

Ranked common signals against future returns using Round 0 sample data.
Score is a blended metric from rank correlation, tail-bucket return spread, and consistency across days.

## Quick Read

Top-ranked signals on this sample:
- `micro_gap`: score `47.5`, Spearman `0.144`, tail spread `3.964`
- `fair_value_delta`: score `47.5`, Spearman `0.144`, tail spread `3.964`
- `imbalance`: score `46.1`, Spearman `-0.147`, tail spread `-3.662`
- `book_pressure`: score `46.1`, Spearman `-0.147`, tail spread `-3.662`
- `signed_flow_proxy`: score `40.0`, Spearman `0.028`, tail spread `3.750`

`RSI14` ranks at score `23.8` for `future_ret_5`: useful, but not dominant.
`ATR14` ranks at score `22.8` for `future_ret_5`: weak as a standalone directional signal.

## Top Signals: Next Step

| signal            | target       |   samples |       corr |   tail_spread |   consistency |   score |
|:------------------|:-------------|----------:|-----------:|--------------:|--------------:|--------:|
| micro_gap         | future_ret_1 |     29997 |  0.262739  |      4.22681  |      0.996228 | 55.5093 |
| fair_value_delta  | future_ret_1 |     29997 |  0.262739  |      4.22681  |      0.996228 | 55.5093 |
| imbalance         | future_ret_1 |     29997 | -0.266432  |     -3.96502  |      0.995706 | 54.3929 |
| book_pressure     | future_ret_1 |     29997 | -0.266423  |     -3.96502  |      0.99571  | 54.3925 |
| signed_flow_proxy | future_ret_1 |     29997 |  0.0470205 |      4.50133  |      0.98934  | 44.8796 |
| ret1              | future_ret_1 |     29997 | -0.0882086 |     -0.769309 |      0.992869 | 28.5554 |
| ret2              | future_ret_1 |     29997 | -0.0644921 |     -0.493879 |      0.982808 | 25.6726 |
| ret3              | future_ret_1 |     29997 | -0.0609717 |     -0.453922 |      0.988111 | 25.3853 |
| flow_pressure     | future_ret_1 |     29997 |  0.0226348 |      0.751036 |      0.988995 | 24.78   |
| rsi7              | future_ret_1 |     29997 | -0.054499  |     -0.392917 |      0.985378 | 24.6696 |
| ret5              | future_ret_1 |     29997 | -0.0493332 |     -0.378368 |      0.989432 | 24.3938 |
| breakout_up_20    | future_ret_1 |     29985 | -0.0463876 |     -0.406312 |      0.983731 | 24.2575 |

## Top Signals: future_ret_5

| signal            | target       |   samples |       corr |   tail_spread |   consistency |   score |
|:------------------|:-------------|----------:|-----------:|--------------:|--------------:|--------:|
| micro_gap         | future_ret_5 |     29985 |  0.143518  |      3.96352  |      0.988622 | 47.4836 |
| fair_value_delta  | future_ret_5 |     29985 |  0.143518  |      3.96352  |      0.988622 | 47.4836 |
| imbalance         | future_ret_5 |     29985 | -0.146732  |     -3.66211  |      0.987445 | 46.1297 |
| book_pressure     | future_ret_5 |     29985 | -0.146721  |     -3.66211  |      0.987435 | 46.1289 |
| signed_flow_proxy | future_ret_5 |     29985 |  0.0275082 |      3.7496   |      0.984535 | 39.9516 |
| ret1              | future_ret_5 |     29985 | -0.0500634 |     -0.740122 |      0.988037 | 26.2148 |
| ret2              | future_ret_5 |     29985 | -0.0405432 |     -0.508488 |      0.983674 | 24.4458 |
| ret3              | future_ret_5 |     29985 | -0.0396857 |     -0.513904 |      0.984517 | 24.4426 |
| breakout_up_20    | future_ret_5 |     29973 | -0.0357865 |     -0.542556 |      0.975826 | 24.1975 |
| rsi7              | future_ret_5 |     29985 | -0.0388154 |     -0.508555 |      0.975346 | 24.1845 |
| slow_gap          | future_ret_5 |     29985 | -0.0336896 |     -0.492246 |      0.983471 | 23.9836 |
| rsi21             | future_ret_5 |     29985 | -0.032215  |     -0.482691 |      0.9852   | 23.8893 |

## Strongest Tail Effects: future_ret_5

| signal            |   low_bucket_mean |   high_bucket_mean |   bucket_spread |
|:------------------|------------------:|-------------------:|----------------:|
| micro_gap         |      -0.064323    |           3.8992   |        3.96352  |
| fair_value_delta  |      -0.064323    |           3.8992   |        3.96352  |
| signed_flow_proxy |       0.00040036  |           3.75     |        3.7496   |
| book_pressure     |       0.0597913   |          -3.60232  |       -3.66211  |
| imbalance         |       0.0597913   |          -3.60232  |       -3.66211  |
| ret1              |       0.370359    |          -0.369762 |       -0.740122 |
| flow_pressure     |       0.000802005 |           0.55     |        0.549198 |
| breakout_up_20    |       0.225495    |          -0.317061 |       -0.542556 |
| ret3              |       0.202778    |          -0.311125 |       -0.513904 |
| rsi7              |       0.196065    |          -0.31249  |       -0.508555 |
| ret2              |       0.20095     |          -0.307539 |       -0.508488 |
| slow_gap          |       0.286226    |          -0.20602  |       -0.492246 |
