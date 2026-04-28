"""Command-line entrypoints for the Prosperity research toolkit."""

from __future__ import annotations

import argparse
import json

from pathlib import Path

from .dashboard import export_product_html, run_dashboard
from .data import available_products, load_dataset, select_market_slice, summarize_market
from .export import scaffold_trader
from .features import add_trade_features
from .replay import ReplayEngine
from .strategies import strategy_registry
from .utils import ensure_directory


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="prosperity",
        description="Local research, charting, replay, and trader-scaffolding toolkit for IMC Prosperity.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect", help="Summarize available rounds, days, products, and row counts.")
    inspect_parser.add_argument("--data-dir", default="Round 0/data", help="Directory containing Prosperity CSV exports.")

    plot_parser = subparsers.add_parser("plot", help="Export a standalone HTML analysis chart for one product/day.")
    plot_parser.add_argument("--data-dir", default="Round 0/data", help="Directory containing Prosperity CSV exports.")
    plot_parser.add_argument("--product", required=True, help="Product symbol to chart.")
    plot_parser.add_argument("--day", type=int, help="Optional day filter.")
    plot_parser.add_argument("--output", required=True, help="Destination HTML file.")

    feature_parser = subparsers.add_parser("features", help="Compute enriched feature tables for one product/day.")
    feature_parser.add_argument("--data-dir", default="Round 0/data", help="Directory containing Prosperity CSV exports.")
    feature_parser.add_argument("--product", required=True, help="Product symbol to analyze.")
    feature_parser.add_argument("--day", type=int, help="Optional day filter.")
    feature_parser.add_argument("--output", help="Optional CSV output path for the generated features.")

    backtest_parser = subparsers.add_parser("backtest", help="Replay one strategy over one product/day slice.")
    backtest_parser.add_argument("--data-dir", default="Round 0/data", help="Directory containing Prosperity CSV exports.")
    backtest_parser.add_argument("--product", required=True, help="Product symbol to replay.")
    backtest_parser.add_argument("--day", type=int, help="Optional day filter.")
    backtest_parser.add_argument(
        "--strategy",
        default="anchored",
        choices=list(strategy_registry().keys()),
        help="Built-in baseline strategy to run.",
    )

    sweep_parser = subparsers.add_parser("sweep", help="Compare the built-in baseline strategies on one product/day.")
    sweep_parser.add_argument("--data-dir", default="Round 0/data", help="Directory containing Prosperity CSV exports.")
    sweep_parser.add_argument("--product", required=True, help="Product symbol to replay.")
    sweep_parser.add_argument("--day", type=int, help="Optional day filter.")

    scaffold_parser = subparsers.add_parser("scaffold-trader", help="Write a submission-ready Trader skeleton.")
    scaffold_parser.add_argument("--output", required=True, help="Destination Python file.")
    scaffold_parser.add_argument("--include-bid", action="store_true", help="Include Round 2-style bid() support.")

    dashboard_parser = subparsers.add_parser("dashboard", help="Run the local Dash research dashboard.")
    dashboard_parser.add_argument("--data-dir", default="Round 0/data", help="Directory containing Prosperity CSV exports.")
    dashboard_parser.add_argument("--host", default="127.0.0.1", help="Dashboard bind host.")
    dashboard_parser.add_argument("--port", type=int, default=8050, help="Dashboard bind port.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "inspect":
        prices, trades = load_dataset(args.data_dir)
        print(summarize_market(prices, trades).to_string(index=False))
        print("\nProducts:", ", ".join(available_products(prices)))
        return 0
    if args.command == "plot":
        prices, trades = load_dataset(args.data_dir)
        price_slice, trade_slice = select_market_slice(prices, trades, product=args.product, day=args.day)
        features = add_trade_features(price_slice, trade_slice)
        state = ReplayEngine().replay(price_slice, trade_slice, strategy_registry()["anchored"])
        destination = export_product_html(features, trade_slice, args.output, replay_state=state)
        print(destination)
        return 0
    if args.command == "features":
        prices, trades = load_dataset(args.data_dir)
        price_slice, trade_slice = select_market_slice(prices, trades, product=args.product, day=args.day)
        features = add_trade_features(price_slice, trade_slice)
        if args.output:
            output_path = Path(args.output)
            ensure_directory(output_path.parent if output_path.parent != Path("") else ".")
            features.to_csv(output_path, index=False)
            print(output_path)
        else:
            print(features.head(20).to_string(index=False))
        return 0
    if args.command == "backtest":
        prices, trades = load_dataset(args.data_dir)
        price_slice, trade_slice = select_market_slice(prices, trades, product=args.product, day=args.day)
        strategy = strategy_registry()[args.strategy]
        state = ReplayEngine().replay(price_slice, trade_slice, strategy)
        print(json.dumps({"cash": state.cash, "marked_pnl": state.marked_pnl, "fills": len(state.fills), "rejects": len(state.rejected_orders)}, indent=2))
        return 0
    if args.command == "sweep":
        prices, trades = load_dataset(args.data_dir)
        price_slice, trade_slice = select_market_slice(prices, trades, product=args.product, day=args.day)
        results = []
        for name, strategy in strategy_registry().items():
            state = ReplayEngine().replay(price_slice, trade_slice, strategy)
            results.append({"strategy": name, "marked_pnl": state.marked_pnl, "fills": len(state.fills)})
        results.sort(key=lambda item: item["marked_pnl"], reverse=True)
        print(json.dumps(results, indent=2))
        return 0
    if args.command == "scaffold-trader":
        print(scaffold_trader(args.output, include_bid=args.include_bid))
        return 0
    if args.command == "dashboard":
        run_dashboard(data_dir=args.data_dir, host=args.host, port=args.port)
        return 0
    parser.error(f"Unhandled command {args.command}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
