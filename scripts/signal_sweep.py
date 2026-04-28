#!/usr/bin/env python
"""Rank common Prosperity Round 0 signals for a given product.

This script is meant to turn the Round 0 CSVs into an evidence-driven signal
report instead of another round of threshold guessing. It computes a compact
set of common directional, mean-reversion, volatility, and book-pressure
signals, then scores them against future returns on multiple horizons.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from prosperity.data import load_dataset, select_market_slice
from prosperity.features import add_trade_features, product_feature_registry


def _compute_rsi(series: pd.Series, period: int) -> pd.Series:
    delta = series.diff().fillna(0.0)
    gains = delta.clip(lower=0.0)
    losses = -delta.clip(upper=0.0)
    avg_gain = gains.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = losses.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    return (100 - (100 / (1 + rs))).fillna(50.0)


def _build_signal_frame(data_dir: str | Path, product: str) -> pd.DataFrame:
    prices, trades = load_dataset(data_dir)
    price_slice, trade_slice = select_market_slice(prices, trades, product=product)
    window = int(product_feature_registry().get(product, {}).get("window", 25))
    frame = add_trade_features(price_slice, trade_slice, window=window)
    grouped = frame.groupby(["round_id", "day", "product"], sort=False)

    frame["ret1"] = grouped["mid_price"].diff().fillna(0.0)
    frame["ret2"] = grouped["mid_price"].diff(2).fillna(0.0)
    frame["ret3"] = grouped["mid_price"].diff(3).fillna(0.0)
    frame["ret5"] = grouped["mid_price"].diff(5).fillna(0.0)
    frame["ema_fast_8"] = grouped["mid_price"].transform(lambda s: s.ewm(span=8, adjust=False).mean())
    frame["ema_slow_32"] = grouped["mid_price"].transform(lambda s: s.ewm(span=32, adjust=False).mean())
    frame["ema_gap"] = frame["ema_fast_8"] - frame["ema_slow_32"]
    frame["slow_gap"] = frame["mid_price"] - frame["ema_slow_32"]
    frame["rolling_high_20"] = grouped["mid_price"].transform(lambda s: s.rolling(20, min_periods=5).max())
    frame["rolling_low_20"] = grouped["mid_price"].transform(lambda s: s.rolling(20, min_periods=5).min())
    frame["breakout_up_20"] = frame["mid_price"] - frame["rolling_high_20"]
    frame["breakout_down_20"] = frame["mid_price"] - frame["rolling_low_20"]
    frame["rsi7"] = grouped["mid_price"].transform(lambda s: _compute_rsi(s, 7))
    frame["rsi14"] = grouped["mid_price"].transform(lambda s: _compute_rsi(s, 14))
    frame["rsi21"] = grouped["mid_price"].transform(lambda s: _compute_rsi(s, 21))

    true_range = pd.concat(
        [
            (frame["best_ask"] - frame["best_bid"]).abs(),
            (frame["best_ask"] - grouped["mid_price"].shift(1)).abs(),
            (frame["best_bid"] - grouped["mid_price"].shift(1)).abs(),
        ],
        axis=1,
    ).max(axis=1)
    frame["atr14"] = true_range.groupby([frame["round_id"], frame["day"], frame["product"]], sort=False).transform(
        lambda s: s.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()
    )
    frame["atr_pct"] = (frame["atr14"] / frame["mid_price"]).replace([np.inf, -np.inf], np.nan)
    frame["vol_z"] = grouped["volatility"].transform(
        lambda s: ((s - s.rolling(50, min_periods=10).mean()) / s.rolling(50, min_periods=10).std()).fillna(0.0)
    )
    frame["micro_gap"] = frame["microprice"] - frame["mid_price"]
    frame["book_pressure"] = frame["imbalance"] * frame["spread"]
    frame["flow_pressure"] = frame["signed_flow_proxy"].rolling(5, min_periods=1).mean()
    frame["trade_rate_delta"] = grouped["trade_rate"].diff().fillna(0.0)
    frame["zscore_x_atr"] = frame["zscore"] * frame["atr_pct"].fillna(0.0)
    frame["imbalance_x_gap"] = frame["imbalance"] * frame["slow_gap"]
    frame["rsi14_centered"] = frame["rsi14"] - 50.0

    for horizon in (1, 3, 5, 10):
        frame[f"future_ret_{horizon}"] = grouped["mid_price"].shift(-horizon) - frame["mid_price"]

    return frame


def _score_signal(frame: pd.DataFrame, signal: str, target: str) -> dict[str, float | int | str]:
    subset = frame[[signal, target, "day"]].replace([np.inf, -np.inf], np.nan).dropna()
    if len(subset) < 50 or subset[signal].nunique() < 8:
        return {
            "signal": signal,
            "target": target,
            "samples": len(subset),
            "corr": np.nan,
            "tail_spread": np.nan,
            "consistency": np.nan,
            "score": np.nan,
        }

    corr = subset[signal].corr(subset[target], method="spearman")
    try:
        quantiles = pd.qcut(subset[signal], q=5, duplicates="drop")
        bucket_means = subset.groupby(quantiles, observed=False)[target].mean()
        tail_spread = float(bucket_means.iloc[-1] - bucket_means.iloc[0]) if len(bucket_means) >= 2 else np.nan
    except ValueError:
        tail_spread = np.nan

    day_corrs = subset.groupby("day", sort=False)[[signal, target]].apply(
        lambda g: g[signal].corr(g[target], method="spearman")
    ).dropna()
    if len(day_corrs) >= 2:
        same_sign_share = float((np.sign(day_corrs) == np.sign(corr)).mean())
        consistency = same_sign_share * (1.0 - min(day_corrs.std(), 1.0))
    elif len(day_corrs) == 1:
        consistency = 0.5 if np.sign(day_corrs.iloc[0]) == np.sign(corr) else 0.0
    else:
        consistency = np.nan

    score = 100.0 * (
        0.55 * abs(corr if not pd.isna(corr) else 0.0)
        + 0.25 * min(abs(tail_spread if not pd.isna(tail_spread) else 0.0) / 5.0, 1.0)
        + 0.20 * (consistency if not pd.isna(consistency) else 0.0)
    )
    return {
        "signal": signal,
        "target": target,
        "samples": len(subset),
        "corr": float(corr) if not pd.isna(corr) else np.nan,
        "tail_spread": tail_spread,
        "consistency": consistency,
        "score": score,
    }


def _top_bucket_table(frame: pd.DataFrame, signals: list[str], target: str) -> pd.DataFrame:
    rows: list[dict[str, float | str]] = []
    for signal in signals:
        subset = frame[[signal, target]].replace([np.inf, -np.inf], np.nan).dropna()
        if len(subset) < 50 or subset[signal].nunique() < 8:
            continue
        try:
            quantiles = pd.qcut(subset[signal], q=5, duplicates="drop")
        except ValueError:
            continue
        grouped = subset.groupby(quantiles, observed=False)[target].mean()
        if len(grouped) < 2:
            continue
        rows.append(
            {
                "signal": signal,
                "low_bucket_mean": float(grouped.iloc[0]),
                "high_bucket_mean": float(grouped.iloc[-1]),
                "bucket_spread": float(grouped.iloc[-1] - grouped.iloc[0]),
            }
        )
    return pd.DataFrame(rows).sort_values("bucket_spread", key=lambda s: s.abs(), ascending=False)


def _write_report(
    output_path: Path,
    *,
    product: str,
    scores: pd.DataFrame,
    future_target: str,
    top_buckets: pd.DataFrame,
) -> None:
    top_next = scores[scores["target"] == "future_ret_1"].head(12)
    top_short = scores[scores["target"] == future_target].head(12)
    summary_rows = top_short.head(5)
    summary_lines = [
        f"- `{row.signal}`: score `{row.score:.1f}`, Spearman `{row.corr:.3f}`, tail spread `{row.tail_spread:.3f}`"
        for row in summary_rows.itertuples(index=False)
    ]
    rsi_row = scores[(scores["target"] == future_target) & (scores["signal"] == "rsi14")].head(1)
    atr_row = scores[(scores["target"] == future_target) & (scores["signal"] == "atr14")].head(1)
    lines = [
        f"# {product} Signal Sweep",
        "",
        "Ranked common signals against future returns using Round 0 sample data.",
        "Score is a blended metric from rank correlation, tail-bucket return spread, and consistency across days.",
        "",
        "## Quick Read",
        "",
        "Top-ranked signals on this sample:",
        *summary_lines,
        "",
    ]
    if not rsi_row.empty and not atr_row.empty:
        lines.extend(
            [
                f"`RSI14` ranks at score `{float(rsi_row['score'].iloc[0]):.1f}` for `{future_target}`: useful, but not dominant.",
                f"`ATR14` ranks at score `{float(atr_row['score'].iloc[0]):.1f}` for `{future_target}`: weak as a standalone directional signal.",
                "",
            ]
        )
    lines.extend(
        [
        "## Top Signals: Next Step",
        "",
        top_next.to_markdown(index=False),
        "",
        f"## Top Signals: {future_target}",
        "",
        top_short.to_markdown(index=False),
        "",
        f"## Strongest Tail Effects: {future_target}",
        "",
        top_buckets.head(12).to_markdown(index=False),
        "",
        ]
    )
    output_path.write_text("\n".join(lines))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rank common Round 0 signals for a product.")
    parser.add_argument("--data-dir", default="Round 0/data", help="Directory containing Round 0 CSVs.")
    parser.add_argument("--product", default="TOMATOES", help="Product symbol to analyze.")
    parser.add_argument(
        "--output-dir",
        default="Round 0/research",
        help="Directory where the report and ranked CSV will be written.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    frame = _build_signal_frame(args.data_dir, args.product)
    signal_columns = [
        "ret1",
        "ret2",
        "ret3",
        "ret5",
        "zscore",
        "momentum",
        "ema_gap",
        "slow_gap",
        "breakout_up_20",
        "breakout_down_20",
        "rsi7",
        "rsi14",
        "rsi21",
        "rsi14_centered",
        "atr14",
        "atr_pct",
        "volatility",
        "vol_z",
        "micro_gap",
        "fair_value_delta",
        "imbalance",
        "book_pressure",
        "trade_rate",
        "trade_rate_delta",
        "trade_volume",
        "flow_pressure",
        "signed_flow_proxy",
        "zscore_x_atr",
        "imbalance_x_gap",
    ]
    targets = ["future_ret_1", "future_ret_3", "future_ret_5", "future_ret_10"]

    rows: list[dict[str, float | int | str]] = []
    for target in targets:
        for signal in signal_columns:
            rows.append(_score_signal(frame, signal, target))
    scores = pd.DataFrame(rows).sort_values(["target", "score"], ascending=[True, False]).reset_index(drop=True)
    top_buckets = _top_bucket_table(frame, signal_columns, "future_ret_5")

    csv_path = output_dir / f"{args.product.lower()}_signal_ranking.csv"
    report_path = output_dir / f"{args.product.lower()}_signal_report.md"
    scores.to_csv(csv_path, index=False)
    _write_report(report_path, product=args.product, scores=scores, future_target="future_ret_5", top_buckets=top_buckets)

    print(f"Wrote ranking CSV to {csv_path}")
    print(f"Wrote Markdown report to {report_path}")
    print()
    print(scores[scores["target"] == "future_ret_5"].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
