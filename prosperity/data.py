"""Normalized data-loading helpers for Prosperity round CSVs.

Primary entrypoints:

- `load_prices(data_dir)` loads and normalizes all `prices_*.csv` files.
- `load_trades(data_dir)` loads and normalizes all `trades_*.csv` files.
- `load_dataset(data_dir)` returns `(prices, trades)`.
- `snapshots_from_prices()` and `trades_from_frame()` convert DataFrames into
  typed research objects used by the replay engine.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from .types import BookLevel, BookSnapshot, TradePrint
from .utils import infer_round_from_name

PRICE_PATTERN = re.compile(r"prices_round_(?P<round_id>-?\d+)_day_(?P<day>-?\d+)\.csv")
TRADE_PATTERN = re.compile(r"trades_round_(?P<round_id>-?\d+)_day_(?P<day>-?\d+)\.csv")


def _iter_files(data_dir: str | Path, prefix: str) -> list[Path]:
    return sorted(Path(data_dir).rglob(f"{prefix}_round_*_day_*.csv"))


def _parse_ids(path: Path, pattern: re.Pattern[str]) -> tuple[int, int]:
    match = pattern.search(path.name)
    if match:
        return int(match.group("round_id")), int(match.group("day"))
    return infer_round_from_name(path), 0


def load_prices(data_dir: str | Path) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for path in _iter_files(data_dir, "prices"):
        round_id, day = _parse_ids(path, PRICE_PATTERN)
        frame = pd.read_csv(path, sep=";")
        frame["round_id"] = round_id
        frame["day"] = day
        frames.append(frame)
    if not frames:
        raise FileNotFoundError(f"No price files found in {data_dir}")
    prices = pd.concat(frames, ignore_index=True)
    prices = prices.sort_values(["round_id", "day", "timestamp", "product"]).reset_index(drop=True)
    numeric_columns = [
        "bid_price_1",
        "bid_volume_1",
        "bid_price_2",
        "bid_volume_2",
        "bid_price_3",
        "bid_volume_3",
        "ask_price_1",
        "ask_volume_1",
        "ask_price_2",
        "ask_volume_2",
        "ask_price_3",
        "ask_volume_3",
        "mid_price",
        "profit_and_loss",
    ]
    for column in numeric_columns:
        prices[column] = pd.to_numeric(prices[column], errors="coerce")
    return prices


def load_trades(data_dir: str | Path) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for path in _iter_files(data_dir, "trades"):
        round_id, day = _parse_ids(path, TRADE_PATTERN)
        frame = pd.read_csv(path, sep=";")
        frame["round_id"] = round_id
        frame["day"] = day
        frame = frame.rename(columns={"symbol": "product"})
        frames.append(frame)
    if not frames:
        raise FileNotFoundError(f"No trade files found in {data_dir}")
    trades = pd.concat(frames, ignore_index=True)
    trades = trades.sort_values(["round_id", "day", "timestamp", "product"]).reset_index(drop=True)
    trades["price"] = pd.to_numeric(trades["price"], errors="coerce")
    trades["quantity"] = pd.to_numeric(trades["quantity"], errors="coerce").fillna(0).astype(int)
    return trades


def load_dataset(data_dir: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    return load_prices(data_dir), load_trades(data_dir)


def available_products(prices: pd.DataFrame) -> list[str]:
    return sorted(prices["product"].dropna().unique().tolist())


def select_market_slice(
    prices: pd.DataFrame,
    trades: pd.DataFrame,
    *,
    product: str | None = None,
    day: int | None = None,
    round_id: int | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    price_mask = pd.Series(True, index=prices.index)
    trade_mask = pd.Series(True, index=trades.index)
    if product is not None:
        price_mask &= prices["product"] == product
        trade_mask &= trades["product"] == product
    if day is not None:
        price_mask &= prices["day"] == day
        trade_mask &= trades["day"] == day
    if round_id is not None:
        price_mask &= prices["round_id"] == round_id
        trade_mask &= trades["round_id"] == round_id
    return prices.loc[price_mask].copy(), trades.loc[trade_mask].copy()


def summarize_market(prices: pd.DataFrame, trades: pd.DataFrame) -> pd.DataFrame:
    grouped_prices = prices.groupby(["round_id", "day", "product"], as_index=False).agg(
        snapshots=("timestamp", "count"),
        min_mid=("mid_price", "min"),
        max_mid=("mid_price", "max"),
        avg_mid=("mid_price", "mean"),
    )
    grouped_trades = trades.groupby(["round_id", "day", "product"], as_index=False).agg(
        trades=("timestamp", "count"),
        volume=("quantity", "sum"),
    )
    return grouped_prices.merge(grouped_trades, how="left", on=["round_id", "day", "product"]).fillna(
        {"trades": 0, "volume": 0}
    )


def _levels_from_row(row: pd.Series, side: str) -> tuple[BookLevel, ...]:
    levels: list[BookLevel] = []
    for level in range(1, 4):
        price = row.get(f"{side}_price_{level}")
        volume = row.get(f"{side}_volume_{level}")
        if pd.notna(price) and pd.notna(volume):
            levels.append(BookLevel(price=int(price), volume=int(abs(volume))))
    return tuple(levels)


def snapshots_from_prices(prices: pd.DataFrame) -> list[BookSnapshot]:
    snapshots: list[BookSnapshot] = []
    for _, row in prices.iterrows():
        snapshots.append(
            BookSnapshot(
                round_id=int(row["round_id"]),
                day=int(row["day"]),
                timestamp=int(row["timestamp"]),
                product=str(row["product"]),
                bid_levels=_levels_from_row(row, "bid"),
                ask_levels=_levels_from_row(row, "ask"),
                mid_price=float(row["mid_price"]),
                profit_and_loss=float(row["profit_and_loss"]) if pd.notna(row["profit_and_loss"]) else None,
            )
        )
    return snapshots


def trades_from_frame(trades: pd.DataFrame) -> list[TradePrint]:
    records: list[TradePrint] = []
    for _, row in trades.iterrows():
        buyer = row.get("buyer")
        seller = row.get("seller")
        records.append(
            TradePrint(
                round_id=int(row["round_id"]),
                day=int(row["day"]),
                timestamp=int(row["timestamp"]),
                product=str(row["product"]),
                price=float(row["price"]),
                quantity=int(row["quantity"]),
                buyer=None if pd.isna(buyer) else str(buyer),
                seller=None if pd.isna(seller) else str(seller),
                currency=None if pd.isna(row.get("currency")) else str(row.get("currency")),
            )
        )
    return records
