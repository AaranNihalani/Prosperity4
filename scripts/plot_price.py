import argparse
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp")

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import ScalarFormatter

from prosperity.data import load_dataset, select_market_slice
from prosperity.features import add_trade_features, product_feature_registry


def prepare_frames(feature_frame: pd.DataFrame, trade_frame: pd.DataFrame):
    featured = feature_frame.sort_values(["day", "timestamp"]).reset_index(drop=True).copy()
    featured["plot_index"] = range(len(feature_frame))
    featured["ema_fast"] = featured.groupby("day", sort=False)["mid_price"].transform(
        lambda s: s.ewm(span=12, adjust=False).mean()
    )
    featured["ema_slow"] = featured.groupby("day", sort=False)["mid_price"].transform(
        lambda s: s.ewm(span=48, adjust=False).mean()
    )
    featured["fair_proxy"] = 0.6 * featured["ema_fast"] + 0.4 * featured["microprice"]
    featured["rolling_high"] = featured.groupby("day", sort=False)["mid_price"].transform(
        lambda s: s.rolling(50, min_periods=1).max()
    )
    featured["rolling_low"] = featured.groupby("day", sort=False)["mid_price"].transform(
        lambda s: s.rolling(50, min_periods=1).min()
    )

    trades = trade_frame.sort_values(["day", "timestamp"]).reset_index(drop=True).copy()
    if not trades.empty:
        plot_lookup = featured[["day", "timestamp", "plot_index"]]
        trades = trades.merge(plot_lookup, on=["day", "timestamp"], how="left")
    return featured, trades


def add_day_boundaries(axes, feature_frame: pd.DataFrame):
    starts = feature_frame.groupby("day", sort=False)["plot_index"].min().tolist()
    labels = feature_frame.groupby("day", sort=False).size().index.tolist()
    for axis in axes:
        for boundary in starts[1:]:
            axis.axvline(boundary, color="gray", linestyle="--", linewidth=0.8, alpha=0.35)
    for day, start in zip(labels, starts, strict=False):
        axes[0].text(start, 1.02, f"day {day}", transform=axes[0].get_xaxis_transform(), fontsize=9)


def apply_numeric_formatter(axes):
    for axis in axes:
        formatter = ScalarFormatter(useOffset=False)
        formatter.set_scientific(False)
        axis.yaxis.set_major_formatter(formatter)


def build_price_figure(feature_frame: pd.DataFrame, trade_frame: pd.DataFrame, product: str, day: int | None):
    x = feature_frame["plot_index"]
    cfg = product_feature_registry().get(product, {})
    anchor = cfg.get("fair_value_anchor")

    if product == "EMERALDS" and anchor is not None:
        fig, axes = plt.subplots(5, 1, figsize=(18, 17), sharex=False)
        mid_delta = feature_frame["mid_price"] - anchor
        bid_delta = feature_frame["best_bid"] - anchor
        ask_delta = feature_frame["best_ask"] - anchor
        micro_delta = feature_frame["microprice"] - anchor
        state_labels = feature_frame["mid_price"].map({9996.0: "discount", 10000.0: "anchor", 10004.0: "premium"}).fillna("other")
        transitions = pd.crosstab(state_labels.shift(1).fillna("start"), state_labels)
        occupancy = (state_labels.value_counts(normalize=True) * 100).reindex(["discount", "anchor", "premium", "other"]).fillna(0.0)

        axes[0].step(x, bid_delta, where="mid", label="Best Bid - 10000", linewidth=1.0, color="#1f77b4")
        axes[0].step(x, ask_delta, where="mid", label="Best Ask - 10000", linewidth=1.0, color="#d62728")
        axes[0].step(x, mid_delta, where="mid", label="Mid - 10000", linewidth=1.4, color="#111111")
        axes[0].step(x, micro_delta, where="mid", label="Microprice - 10000", linewidth=1.0, color="#2ca02c")
        axes[0].axhline(0.0, color="gray", linestyle="--", linewidth=0.8)
        axes[0].set_ylabel("Offset")
        axes[0].set_title("EMERALDS anchor view")
        axes[0].legend(loc="upper right", ncol=4, fontsize=8)
        axes[0].grid(alpha=0.25)

        axes[1].plot(x, feature_frame["spread"], label="Spread", linewidth=1.0, color="#ff7f0e")
        axes[1].plot(x, feature_frame["bid_depth"], label="Bid Depth", linewidth=1.0, color="#1f77b4")
        axes[1].plot(x, feature_frame["ask_depth"], label="Ask Depth", linewidth=1.0, color="#d62728")
        axes[1].set_ylabel("Liquidity")
        axes[1].legend(loc="upper right", ncol=3, fontsize=8)
        axes[1].grid(alpha=0.25)

        level_counts = feature_frame["mid_price"].value_counts().sort_index()
        axes[2].bar([str(int(level)) for level in level_counts.index], level_counts.values, color="#9467bd", alpha=0.8)
        axes[2].set_ylabel("Count")
        axes[2].set_title("EMERALDS mid-price occupancy")
        axes[2].grid(axis="y", alpha=0.25)

        axes[3].bar(occupancy.index, occupancy.values, color=["#d62728", "#111111", "#1f77b4", "#7f7f7f"], alpha=0.85)
        axes[3].set_ylabel("% of observations")
        axes[3].set_title("EMERALDS state occupancy share")
        axes[3].grid(axis="y", alpha=0.25)
        for idx, value in enumerate(occupancy.values):
            axes[3].text(idx, value + 0.5, f"{value:.1f}%", ha="center", fontsize=9)

        transition_pairs = []
        for prev in transitions.index:
            for curr in transitions.columns:
                transition_pairs.append((f"{prev}->{curr}", int(transitions.loc[prev, curr])))
        transition_pairs = sorted(transition_pairs, key=lambda item: item[1], reverse=True)[:8]
        axes[4].bar([label for label, _ in transition_pairs], [value for _, value in transition_pairs], color="#8c564b", alpha=0.85)
        axes[4].set_ylabel("Count")
        axes[4].set_title("Most common EMERALDS state transitions")
        axes[4].grid(axis="y", alpha=0.25)
        axes[4].tick_params(axis="x", rotation=20)
        axes[4].set_xlabel("Transition summary")

        add_day_boundaries(axes[:2], feature_frame)
        apply_numeric_formatter(axes[:2])
        fig.suptitle(f"{product} price report" + (f" day {day}" if day is not None else ""))
        fig.tight_layout()
        return fig

    fig, axes = plt.subplots(3, 1, figsize=(18, 12), sharex=True)

    axes[0].plot(x, feature_frame["best_bid"], label="Best Bid", linewidth=1.0, color="#1f77b4")
    axes[0].plot(x, feature_frame["best_ask"], label="Best Ask", linewidth=1.0, color="#d62728")
    axes[0].plot(x, feature_frame["mid_price"], label="Mid", linewidth=1.4, color="#111111")
    axes[0].plot(x, feature_frame["microprice"], label="Microprice", linewidth=1.0, color="#2ca02c", alpha=0.85)
    axes[0].plot(x, feature_frame["fair_proxy"], label="Fair Proxy", linewidth=1.0, color="#9467bd", alpha=0.9)
    if anchor is not None:
        axes[0].axhline(anchor, color="#ff7f0e", linestyle="--", linewidth=1.0, label=f"Anchor {anchor:.0f}")
    if not trade_frame.empty:
        axes[0].scatter(trade_frame["plot_index"], trade_frame["price"], s=10, alpha=0.35, color="#444444", label="Trades")
    axes[0].set_ylabel("Price")
    axes[0].set_title(f"{product} price view")
    axes[0].legend(loc="upper right", ncol=6, fontsize=8)
    axes[0].grid(alpha=0.25)

    if anchor is not None:
        centered_mid = feature_frame["mid_price"] - anchor
        centered_fair = feature_frame["fair_proxy"] - anchor
        axes[1].plot(x, centered_mid, label="Mid - Anchor", linewidth=1.2, color="#111111")
        axes[1].plot(x, centered_fair, label="Fair Proxy - Anchor", linewidth=1.0, color="#9467bd")
        axes[1].fill_between(x, feature_frame["rolling_low"] - anchor, feature_frame["rolling_high"] - anchor, alpha=0.15, color="#1f77b4", label="50-step range")
        axes[1].axhline(0.0, color="gray", linestyle="--", linewidth=0.8)
        axes[1].set_ylabel("Delta vs anchor")
    else:
        axes[1].plot(x, feature_frame["mid_price"], label="Mid", linewidth=1.2, color="#111111")
        axes[1].plot(x, feature_frame["ema_fast"], label="EMA 12", linewidth=1.0, color="#ff7f0e")
        axes[1].plot(x, feature_frame["ema_slow"], label="EMA 48", linewidth=1.0, color="#9467bd")
        axes[1].fill_between(x, feature_frame["rolling_low"], feature_frame["rolling_high"], alpha=0.15, color="#1f77b4", label="50-step range")
        axes[1].set_ylabel("Trend / range")
    axes[1].legend(loc="upper right", ncol=4, fontsize=8)
    axes[1].grid(alpha=0.25)

    if not trade_frame.empty:
        axes[2].scatter(trade_frame["plot_index"], trade_frame["price"], s=12, color="#222222", alpha=0.55, label="Trade Price")
        qty_axis = axes[2].twinx()
        qty_axis.bar(trade_frame["plot_index"], trade_frame["quantity"], width=1.4, alpha=0.18, color="#1f77b4")
        qty_axis.set_ylabel("Trade Size")
    axes[2].set_ylabel("Trade Price")
    axes[2].set_xlabel("Observation index")
    axes[2].grid(alpha=0.25)

    add_day_boundaries(axes, feature_frame)
    apply_numeric_formatter(axes)
    fig.suptitle(f"{product} price report" + (f" day {day}" if day is not None else ""))
    fig.tight_layout()
    return fig


def build_overlay_figure(feature_frame: pd.DataFrame, trade_frame: pd.DataFrame, product: str, day: int | None):
    fig, axes = plt.subplots(4, 1, figsize=(18, 14), sharex=True)
    x = feature_frame["plot_index"]

    axes[0].plot(x, feature_frame["mid_price"], label="Mid", linewidth=1.2, color="#1f77b4")
    axes[0].plot(x, feature_frame["fair_proxy"], label="Fair Proxy", linewidth=1.0, color="#d62728")
    axes[0].fill_between(
        x,
        feature_frame["rolling_mean"] - 2 * feature_frame["rolling_std"],
        feature_frame["rolling_mean"] + 2 * feature_frame["rolling_std"],
        alpha=0.25,
        color="#bdbdbd",
        label="Rolling mean +/- 2 std",
    )
    axes[0].plot(
        x,
        feature_frame["rolling_mean"] - 2 * feature_frame["rolling_std"],
        linewidth=0.8,
        color="#6b6b6b",
        alpha=0.9,
    )
    axes[0].plot(
        x,
        feature_frame["rolling_mean"] + 2 * feature_frame["rolling_std"],
        linewidth=0.8,
        color="#6b6b6b",
        alpha=0.9,
    )
    axes[0].plot(x, feature_frame["rolling_mean"], label="Rolling Mean", linewidth=1.0, color="#111111")
    axes[0].legend(loc="upper right", ncol=4, fontsize=8)
    axes[0].set_ylabel("Fair / bands")
    axes[0].grid(alpha=0.25)

    axes[1].plot(x, feature_frame["zscore"], label="Z-score", linewidth=1.0, color="#d62728")
    axes[1].plot(x, feature_frame["momentum"], label="Momentum", linewidth=1.0, color="#1f77b4")
    axes[1].axhline(2.0, color="gray", linestyle="--", linewidth=0.8)
    axes[1].axhline(-2.0, color="gray", linestyle="--", linewidth=0.8)
    axes[1].axhline(0.0, color="gray", linestyle=":", linewidth=0.8)
    axes[1].legend(loc="upper right", ncol=3, fontsize=8)
    axes[1].set_ylabel("Signals")
    axes[1].grid(alpha=0.25)

    axes[2].plot(x, feature_frame["spread"], label="Spread", linewidth=1.0, color="#ff7f0e")
    axes[2].plot(x, feature_frame["imbalance"], label="Imbalance", linewidth=1.0, color="#2ca02c")
    axes[2].plot(x, feature_frame["fair_value_delta"], label="Micro - Mid", linewidth=1.0, color="#9467bd")
    axes[2].legend(loc="upper right", ncol=3, fontsize=8)
    axes[2].set_ylabel("Book state")
    axes[2].grid(alpha=0.25)

    axes[3].plot(x, feature_frame["trade_rate"], label="Trade Rate", linewidth=1.0, color="#1f77b4")
    axes[3].plot(x, feature_frame["trade_volume"], label="Trade Volume", linewidth=1.0, color="#d62728", alpha=0.75)
    axes[3].plot(x, feature_frame["signed_flow_proxy"], label="Signed Flow Proxy", linewidth=1.0, color="#8c564b", alpha=0.8)
    if not trade_frame.empty:
        axes[3].scatter(trade_frame["plot_index"], trade_frame["price"], s=6, alpha=0.25, color="#333333")
    axes[3].legend(loc="upper right", ncol=4, fontsize=8)
    axes[3].set_ylabel("Flow")
    axes[3].set_xlabel("Observation index")
    axes[3].grid(alpha=0.25)

    add_day_boundaries(axes, feature_frame)
    apply_numeric_formatter(axes)
    fig.suptitle(f"{product} overlays report" + (f" day {day}" if day is not None else ""))
    fig.tight_layout()
    return fig


def save_reports(feature_frame: pd.DataFrame, trade_frame: pd.DataFrame, product: str, day: int | None, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    suffix = product.lower()
    if day is not None:
        suffix += f"_day_{day}"
    price_path = output_dir / f"{suffix}_price.png"
    overlay_path = output_dir / f"{suffix}_overlays.png"

    price_figure = build_price_figure(feature_frame, trade_frame, product, day)
    price_figure.savefig(price_path, dpi=180, bbox_inches="tight")
    plt.close(price_figure)

    overlay_figure = build_overlay_figure(feature_frame, trade_frame, product, day)
    overlay_figure.savefig(overlay_path, dpi=180, bbox_inches="tight")
    plt.close(overlay_figure)

    return price_path, overlay_path


def main():
    parser = argparse.ArgumentParser(description="Export useful PNG chart packs for one Prosperity product.")
    parser.add_argument("--data-dir", default="Round 0/data", help="Directory containing Prosperity CSV files.")
    parser.add_argument("--product", required=True, help="Product symbol to plot, e.g. EMERALDS.")
    parser.add_argument("--day", type=int, help="Optional day filter.")
    parser.add_argument("--output-dir", default="Round 0/graphs", help="Directory where PNG reports will be written.")
    args = parser.parse_args()

    prices, trades = load_dataset(args.data_dir)
    price_slice, trade_slice = select_market_slice(prices, trades, product=args.product, day=args.day)
    if price_slice.empty:
        raise SystemExit(f"No price data found for product={args.product!r} day={args.day!r}")

    feature_frame = add_trade_features(price_slice, trade_slice)
    feature_frame, trade_frame = prepare_frames(feature_frame, trade_slice)
    output_dir = Path(args.output_dir)
    price_path, overlay_path = save_reports(feature_frame, trade_frame, args.product, args.day, output_dir)
    print(price_path)
    print(overlay_path)


if __name__ == "__main__":
    main()
