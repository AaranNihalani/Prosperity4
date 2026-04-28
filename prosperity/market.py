"""Market state helpers derived from normalized Prosperity order books.

This module contains the reusable book math shared by features, strategies,
dashboard plots, and replay diagnostics.
"""

from __future__ import annotations

from collections import defaultdict

import pandas as pd

from .types import BookSnapshot, TradePrint


def best_bid(snapshot: BookSnapshot) -> int | None:
    return snapshot.bid_levels[0].price if snapshot.bid_levels else None


def best_ask(snapshot: BookSnapshot) -> int | None:
    return snapshot.ask_levels[0].price if snapshot.ask_levels else None


def spread(snapshot: BookSnapshot) -> float | None:
    bid = best_bid(snapshot)
    ask = best_ask(snapshot)
    if bid is None or ask is None:
        return None
    return float(ask - bid)


def total_depth(snapshot: BookSnapshot) -> int:
    return sum(level.volume for level in snapshot.bid_levels) + sum(level.volume for level in snapshot.ask_levels)


def order_book_imbalance(snapshot: BookSnapshot) -> float:
    bid_depth = sum(level.volume for level in snapshot.bid_levels)
    ask_depth = sum(level.volume for level in snapshot.ask_levels)
    total = bid_depth + ask_depth
    if total == 0:
        return 0.0
    return (bid_depth - ask_depth) / total


def microprice(snapshot: BookSnapshot) -> float:
    bid = snapshot.bid_levels[0] if snapshot.bid_levels else None
    ask = snapshot.ask_levels[0] if snapshot.ask_levels else None
    if bid is None or ask is None:
        return snapshot.mid_price
    total = bid.volume + ask.volume
    if total == 0:
        return snapshot.mid_price
    return (ask.price * bid.volume + bid.price * ask.volume) / total


def enrich_prices(prices: pd.DataFrame) -> pd.DataFrame:
    frame = prices.copy()
    frame["best_bid"] = frame["bid_price_1"]
    frame["best_ask"] = frame["ask_price_1"]
    frame["spread"] = frame["best_ask"] - frame["best_bid"]
    frame["bid_depth"] = frame[[f"bid_volume_{level}" for level in range(1, 4)]].fillna(0).abs().sum(axis=1)
    frame["ask_depth"] = frame[[f"ask_volume_{level}" for level in range(1, 4)]].fillna(0).abs().sum(axis=1)
    total_depth = frame["bid_depth"] + frame["ask_depth"]
    frame["imbalance"] = ((frame["bid_depth"] - frame["ask_depth"]) / total_depth).fillna(0.0)
    bid_size = frame["bid_volume_1"].fillna(0).abs()
    ask_size = frame["ask_volume_1"].fillna(0).abs()
    total_size = bid_size + ask_size
    frame["microprice"] = (
        (frame["ask_price_1"] * bid_size + frame["bid_price_1"] * ask_size) / total_size.replace(0, pd.NA)
    ).fillna(frame["mid_price"])
    frame["fair_value_delta"] = frame["microprice"] - frame["mid_price"]
    return frame


def aggregate_trade_flow(trades: list[TradePrint]) -> dict[int, dict[str, float]]:
    by_timestamp: dict[int, dict[str, float]] = defaultdict(lambda: {"count": 0.0, "volume": 0.0, "notional": 0.0})
    for trade in trades:
        bucket = by_timestamp[trade.timestamp]
        bucket["count"] += 1
        bucket["volume"] += trade.quantity
        bucket["notional"] += trade.quantity * trade.price
    return dict(by_timestamp)
