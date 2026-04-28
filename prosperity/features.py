"""Feature engineering utilities for local Prosperity research.

The functions here augment normalized price/trade tables with rolling book,
flow, and signal columns suitable for dashboards and backtests.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .market import enrich_prices


def add_rolling_features(prices: pd.DataFrame, window: int = 25) -> pd.DataFrame:
    frame = enrich_prices(prices)
    grouped = frame.groupby(["round_id", "day", "product"], sort=False)
    frame["mid_return"] = grouped["mid_price"].diff().fillna(0.0)
    frame["log_return"] = grouped["mid_price"].transform(
        lambda s: np.log(s / s.shift(1)).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    )
    frame["rolling_mean"] = grouped["mid_price"].transform(lambda s: s.rolling(window, min_periods=1).mean())
    frame["rolling_std"] = grouped["mid_price"].transform(lambda s: s.rolling(window, min_periods=1).std()).fillna(0.0)
    safe_std = frame["rolling_std"].where(frame["rolling_std"] != 0)
    frame["zscore"] = ((frame["mid_price"] - frame["rolling_mean"]) / safe_std).fillna(0.0)
    frame["momentum"] = grouped["mid_price"].diff(window).fillna(0.0)
    frame["volatility"] = grouped["mid_return"].transform(lambda s: s.rolling(window, min_periods=1).std()).fillna(0.0)
    return frame


def add_trade_features(prices: pd.DataFrame, trades: pd.DataFrame, window: int = 25) -> pd.DataFrame:
    frame = add_rolling_features(prices, window=window)
    trade_agg = (
        trades.groupby(["round_id", "day", "product", "timestamp"], as_index=False)
        .agg(trade_count=("quantity", "count"), trade_volume=("quantity", "sum"), vwap=("price", "mean"))
    )
    merged = frame.merge(trade_agg, how="left", on=["round_id", "day", "product", "timestamp"])
    merged[["trade_count", "trade_volume"]] = merged[["trade_count", "trade_volume"]].fillna(0.0)
    merged["trade_rate"] = (
        merged.groupby(["round_id", "day", "product"], sort=False)["trade_count"]
        .transform(lambda s: s.rolling(window, min_periods=1).mean())
        .fillna(0.0)
    )
    merged["signed_flow_proxy"] = merged["trade_volume"] * merged["fair_value_delta"].fillna(0.0)
    return merged


def product_feature_registry() -> dict[str, dict[str, int | float]]:
    return {
        "EMERALDS": {"fair_value_anchor": 10000.0, "window": 50},
        "TOMATOES": {"fair_value_anchor": 5000.0, "window": 25},
    }
