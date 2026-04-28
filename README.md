# Prosperity 4 Research Repo

Local repo for Prosperity 4 research, replay, charting, and submission development.

It contains a reusable Python toolkit under [`prosperity`](/Users/aarannihalani/Downloads/Prosperity/prosperity), plus round-specific work under [`Round 0`](/Users/aarannihalani/Downloads/Prosperity/Round%200).

## Round 0 Brief

This repo is currently tuned for the tutorial round, "Simulator Practice", with the products and constraints from the provided briefing:

- `EMERALDS`: stable-value product, useful for anchored fair-value and passive-fill research.
- `TOMATOES`: more dynamic product, useful for short-horizon flow and execution research.
- Position limit: `80` for both `EMERALDS` and `TOMATOES`.
- Manual: not provided for this round.

The toolkit now treats those 80-lot limits as the default product configs for Round 0 research and replay unless you override them explicitly.

## What This Repo Contains

The package is organized around three workflows:

1. Load round CSVs into normalized pandas tables and typed research objects.
2. Derive book/flow features, inspect products, and replay baseline strategies.
3. Export charts and generate lightweight submission-side `Trader` files.

Round 0 data is included under [`Round 0`](/Users/aarannihalani/Downloads/Prosperity/Round%200), with CSVs stored in [`Round 0/data`](/Users/aarannihalani/Downloads/Prosperity/Round%200/data) for local research on `EMERALDS` and `TOMATOES`.

## Install

```bash
python -m pip install -e .[dev]
```

## Quick Start

Inspect the dataset:

```bash
prosperity inspect --data-dir "Round 0/data"
```

Generate a feature table:

```bash
prosperity features --data-dir "Round 0/data" --product EMERALDS --day -2 --output round0_emeralds_features.csv
```

Run a baseline replay:

```bash
prosperity backtest --data-dir "Round 0/data" --product TOMATOES --day -1 --strategy spread
```

Compare all built-in baselines:

```bash
prosperity sweep --data-dir "Round 0/data" --product TOMATOES --day -1
```

Export a standalone HTML analysis view:

```bash
prosperity plot --data-dir "Round 0/data" --product EMERALDS --day -2 --output emeralds_report.html
```

Run the local dashboard:

```bash
prosperity dashboard --data-dir "Round 0/data" --host 127.0.0.1 --port 8050
```

Generate a trader skeleton:

```bash
prosperity scaffold-trader --output trader.py --include-bid
```

## CLI Tools

`inspect`

- Loads all price/trade CSVs from `--data-dir`.
- Prints a grouped summary by `round_id`, `day`, and `product`.
- Use it first to verify row counts and available symbols.

`features`

- Builds the enriched feature table used by the dashboard and replays.
- Prints the first rows to stdout by default.
- Use `--output` to persist the result as CSV.

`backtest`

- Replays one built-in strategy over one `product` and optional `day`.
- Prints final `cash`, marked PnL, fill count, and reject count as JSON.
- Strategies currently available: `anchored`, `inventory`, `spread`.

`sweep`

- Replays all built-in strategies on the same market slice.
- Prints ranked results as JSON.
- Use it to compare baseline behavior before writing a custom strategy.

`plot`

- Generates a standalone Plotly HTML report without needing the live Dash app.
- The report includes price structure, liquidity, flow, signals, and replay panels.

`dashboard`

- Starts a local Dash app for interactive analysis.
- Use the dropdowns to switch product, day, and strategy.
- Best for browsing Round 0 structure and replay behavior visually.

`scaffold-trader`

- Writes a minimal Prosperity-compatible `Trader` class to a Python file.
- `--include-bid` adds Round 2 `bid()` support.

## File Guide

[`prosperity/data.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/data.py)

- Loads `prices_round_*_day_*.csv` and `trades_round_*_day_*.csv`.
- Infers `round_id` and `day` from filenames.
- Normalizes types and sorts rows by market time.
- Converts DataFrames into typed `BookSnapshot` and `TradePrint` objects.

[`prosperity/market.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/market.py)

- Provides reusable order-book math such as best bid/ask, spread, depth, imbalance, and microprice.
- Enriches price tables with derived columns for downstream features and plots.

[`prosperity/features.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/features.py)

- Adds rolling returns, z-scores, momentum, volatility, and aligned trade-flow features.
- Holds product-specific feature defaults used to seed research presets.

[`prosperity/replay.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/replay.py)

- Simulates the Prosperity one-iteration order lifecycle.
- Validates aggregate buy/sell volume against position limits before applying fills.
- Tracks positions, cash, fills, rejects, and marked PnL in `ReplayState`.

[`prosperity/strategies.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/strategies.py)

- Defines the internal strategy interface.
- Includes built-in baselines for anchored mean reversion, inventory-aware quoting, and spread capture.
- `strategy_registry()` is what the CLI and dashboard expose.

[`prosperity/export.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/export.py)

- Serializes and deserializes `traderData`.
- Checks payload size against the 50k-character platform limit.
- Parses debug logs and builds trader skeleton source code.

[`prosperity/dashboard.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/dashboard.py)

- Builds the Dash application and Plotly figures.
- Exports standalone HTML reports for offline analysis.

[`prosperity/cli.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/cli.py)

- Wires package functionality into the `prosperity` terminal command.
- Entry point for inspection, plotting, feature generation, backtests, sweeps, and scaffolding.

[`prosperity/types.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/types.py)

- Contains the shared typed objects used across the package:
  `BookLevel`, `BookSnapshot`, `TradePrint`, `OrderIntent`, `FillEvent`, `RejectedOrder`, and `ReplayState`.

[`prosperity/config.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/config.py)

- Stores per-product config such as fair value anchors, position limits, passive fill fraction, and feature windows.

[`prosperity/utils.py`](/Users/aarannihalani/Downloads/Prosperity/prosperity/utils.py)

- Small helpers for directory creation and round inference from local paths.

[`tests/test_data.py`](/Users/aarannihalani/Downloads/Prosperity/tests/test_data.py)

- Validates Round 0 loading, slicing, and grouped summary behavior.

[`tests/test_market_features.py`](/Users/aarannihalani/Downloads/Prosperity/tests/test_market_features.py)

- Validates book-math enrichment and trade/feature alignment.

[`tests/test_replay.py`](/Users/aarannihalani/Downloads/Prosperity/tests/test_replay.py)

- Covers position-limit validation and core replay accounting.

[`tests/test_dashboard.py`](/Users/aarannihalani/Downloads/Prosperity/tests/test_dashboard.py)

- Ensures chart generation works or fails cleanly when Dash/Plotly are unavailable.

[`tests/test_export.py`](/Users/aarannihalani/Downloads/Prosperity/tests/test_export.py)

- Checks trader export helpers, `traderData` round trips, and compatibility parsers.

## Python Usage

Load and slice data:

```python
from prosperity.data import load_dataset, select_market_slice

prices, trades = load_dataset("Round 0/data")
emeralds_prices, emeralds_trades = select_market_slice(
    prices,
    trades,
    product="EMERALDS",
    day=-2,
)
```

Build features:

```python
from prosperity.features import add_trade_features

feature_frame = add_trade_features(emeralds_prices, emeralds_trades, window=50)
```

Replay a baseline strategy:

```python
from prosperity.replay import ReplayEngine
from prosperity.strategies import strategy_registry

engine = ReplayEngine()
state = engine.replay(emeralds_prices, emeralds_trades, strategy_registry()["anchored"])
print(state.marked_pnl, len(state.fills))
```

Export a report:

```python
from prosperity.dashboard import export_product_html

export_product_html(feature_frame, emeralds_trades, "Round 0/graphs/emeralds_report.html", replay_state=state)
```

Generate a submission template:

```python
from prosperity.export import scaffold_trader

scaffold_trader("trader.py", include_bid=True)
```

## Current Baselines

`anchored`

- Mean-reversion strategy around `config.fair_value` or current mid if no anchor is provided.
- Best suited to anchored products such as Round 0 `EMERALDS`.

`inventory`

- Inventory-aware quoting strategy around microprice.
- Useful for studying how inventory lean changes quoting behavior.

`spread`

- Posts both sides only when the visible spread is wide enough.
- Useful for passive spread-capture experiments on more active books.

## Notes

- Default Round 0 product configs assume an 80-lot position limit for both `EMERALDS` and `TOMATOES`.
- The replay engine models documented one-iteration persistence and aggregate side rejection rules, but it does not attempt hidden-bot reconstruction.
- Conversion support is present through compatibility parsing helpers, but the provided baselines focus on regular trading.
- The generated submission skeleton intentionally stays minimal and Prosperity-compatible.
