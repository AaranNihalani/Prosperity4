# Prosperity Research + Submission Repo

Local repo for Prosperity research, charting, replay/backtesting, and submission development.

The repo has two main parts:

- Round folders (`Round 0/`, `Round 1/`, …) containing CSV data, graphs, logs, and submission-ready `Trader` files.
- A reusable Python toolkit under [`prosperity/`](prosperity) for loading data, feature engineering, plotting, and lightweight replays.

## Repo Layout

- `Round 0/`
  - Tutorial / simulator practice work (e.g. `EMERALDS`, `TOMATOES`).
  - Data: `Round 0/data/`
  - Submission trader: [`Round 0/trader_round0.py`](Round%200/trader_round0.py)
  - Logs: `Round 0/logs/<run_id>/` (`.json` summary, `.log` activity log, `.py` snapshot)
- `Round 1/`
  - Round 1 work (e.g. `ASH_COATED_OSMIUM`, `INTARIAN_PEPPER_ROOT`).
  - Data: `Round 1/data/`
  - Submission trader: [`Round 1/trader_round1.py`](Round%201/trader_round1.py)
  - Research notes: `Round 1/research/`
  - Logs: `Round 1/logs/<run_id>/`
- `prosperity/`
  - Toolkit modules and CLI entrypoint.
- `scripts/`
  - One-off helpers (plotting and signal sweeps).

## Install

```bash
python -m pip install -e .[dev]
```

After install, you can use either:

- `prosperity ...` (installed console script), or
- `python -m prosperity.cli ...` (module invocation)

## Quick Start (Toolkit)

Inspect what’s inside a data directory:

```bash
prosperity inspect --data-dir "Round 1/data"
```

Generate a feature table for one product/day:

```bash
prosperity features --data-dir "Round 1/data" --product ASH_COATED_OSMIUM --day 0 --output osmium_features_day0.csv
```

Run a baseline replay (toolkit baselines are for research, not submissions):

```bash
prosperity backtest --data-dir "Round 1/data" --product ASH_COATED_OSMIUM --day 0 --strategy anchored
```

Compare all built-in baselines:

```bash
prosperity sweep --data-dir "Round 1/data" --product ASH_COATED_OSMIUM --day 0
```

Export a standalone HTML analysis view:

```bash
prosperity plot --data-dir "Round 1/data" --product ASH_COATED_OSMIUM --day 0 --output osmium_report.html
```

Run the local dashboard:

```bash
prosperity dashboard --data-dir "Round 1/data" --host 127.0.0.1 --port 8050
```

## Research Scripts

These scripts write plots/reports into the active round folder.

Plot price + overlay diagnostics:

```bash
python scripts/plot_price.py --data-dir "Round 1/data" --product ASH_COATED_OSMIUM
python scripts/plot_price.py --data-dir "Round 1/data" --product INTARIAN_PEPPER_ROOT
```

Signal sweep (ranks common features against future returns):

```bash
python scripts/signal_sweep.py --data-dir "Round 1/data" --product ASH_COATED_OSMIUM
python scripts/signal_sweep.py --data-dir "Round 1/data" --product INTARIAN_PEPPER_ROOT
```

## Submission Traders

Round-specific submission files live under each round folder:

- Round 0: [`trader_round0.py`](Round%200/trader_round0.py)
- Round 1: [`trader_round1.py`](Round%201/trader_round1.py)

The submission interface used here matches the provided `datamodel.py` in each round folder. For Round 1, the datamodel is [`Round 1/datamodel.py`](Round%201/datamodel.py).

## Logs

Each local/remote run produces a directory under `Round X/logs/<run_id>/` containing:

- `<run_id>.json`: final summary (profit, status, and a copy of the activities log)
- `<run_id>.log`: large activity log (often includes both the CSV-like activity table and execution traces)
- `<run_id>.py`: a snapshot of the trader code used for that run

The most recent Round 1 run in this repo is under:

- [`Round 1/logs/106446/`](Round%201/logs/106446)

## Toolkit Module Guide

- [`prosperity/cli.py`](prosperity/cli.py): CLI entrypoint (`inspect`, `features`, `backtest`, `sweep`, `plot`, `dashboard`, `scaffold-trader`)
- [`prosperity/data.py`](prosperity/data.py): loads/slices `prices_round_*` and `trades_round_*` CSVs into normalized frames
- [`prosperity/features.py`](prosperity/features.py): rolling features (returns, z-scores, momentum, volatility, trade-flow alignment)
- [`prosperity/replay.py`](prosperity/replay.py): simple one-iteration replay engine (position limit validation + mark-to-market)
- [`prosperity/dashboard.py`](prosperity/dashboard.py): Dash app + HTML export helpers
- [`prosperity/strategies.py`](prosperity/strategies.py): research baselines exposed via the CLI
- [`prosperity/config.py`](prosperity/config.py): per-product defaults (limits, passive fill fraction, feature windows)

## Python Usage (Toolkit)

Load and slice data:

```python
from prosperity.data import load_dataset, select_market_slice

prices, trades = load_dataset("Round 1/data")
osmium_prices, osmium_trades = select_market_slice(prices, trades, product="ASH_COATED_OSMIUM", day=0)
```

Build features:

```python
from prosperity.features import add_trade_features

features = add_trade_features(osmium_prices, osmium_trades)
```

Replay a baseline strategy:

```python
from prosperity.replay import ReplayEngine
from prosperity.strategies import strategy_registry

engine = ReplayEngine()
state = engine.replay(osmium_prices, osmium_trades, strategy_registry()["anchored"])
print(state.marked_pnl, len(state.fills))
```

## Notes

- The toolkit replay engine is intentionally simplified and is meant for fast iteration, not perfect exchange reconstruction.
- Round folders may embed additional notes under `Round X/research/` that explain product character and signal rankings.
