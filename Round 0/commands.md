# Round 0 Commands

`python scripts/plot_price.py --data-dir "Round 0/data" --product EMERALDS`

- Generates `Round 0/graphs/emeralds_price.png` and `Round 0/graphs/emeralds_overlays.png`.

`python scripts/plot_price.py --data-dir "Round 0/data" --product TOMATOES`

- Generates `Round 0/graphs/tomatoes_price.png` and `Round 0/graphs/tomatoes_overlays.png`.

`python scripts/signal_sweep.py --data-dir "Round 0/data" --product TOMATOES`

- Ranks common tomato signals against future returns and writes a report under `Round 0/research/`.

`python -m prosperity.cli inspect --data-dir "Round 0/data"`

- Checks that the Round 0 CSV files load and prints a grouped summary.

`python -m prosperity.cli backtest --data-dir "Round 0/data" --product TOMATOES --strategy spread`

- Runs a local replay using the normalized Round 0 data.
