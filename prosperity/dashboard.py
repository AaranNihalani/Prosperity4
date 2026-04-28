"""Dash + Plotly dashboard helpers for local Prosperity market analysis."""

from __future__ import annotations

from pathlib import Path

from .data import available_products, load_dataset, select_market_slice, summarize_market
from .features import add_trade_features
from .replay import ReplayEngine
from .strategies import strategy_registry
from .utils import ensure_directory

try:
    from dash import Dash, Input, Output, dcc, html
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
except ModuleNotFoundError as exc:  # pragma: no cover
    Dash = None
    dash_import_error = exc
else:
    dash_import_error = None


def build_product_figure(feature_frame, trade_frame, replay_state=None):
    if dash_import_error is not None:  # pragma: no cover
        raise RuntimeError("Dash and Plotly are required for charting") from dash_import_error
    fig = make_subplots(
        rows=5,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        subplot_titles=("Price Structure", "Liquidity", "Flow", "Signals", "Strategy Replay"),
    )
    x = feature_frame["timestamp"]
    fig.add_trace(go.Scatter(x=x, y=feature_frame["best_bid"], name="Bid1"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=feature_frame["best_ask"], name="Ask1"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=feature_frame["mid_price"], name="Mid"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=feature_frame["microprice"], name="Microprice"), row=1, col=1)
    fig.add_trace(go.Scatter(x=x, y=feature_frame["spread"], name="Spread"), row=2, col=1)
    fig.add_trace(go.Scatter(x=x, y=feature_frame["bid_depth"], name="Bid Depth"), row=2, col=1)
    fig.add_trace(go.Scatter(x=x, y=feature_frame["ask_depth"], name="Ask Depth"), row=2, col=1)
    fig.add_trace(go.Bar(x=trade_frame["timestamp"], y=trade_frame["quantity"], name="Trade Size"), row=3, col=1)
    fig.add_trace(go.Scatter(x=x, y=feature_frame["trade_rate"], name="Trade Rate"), row=3, col=1)
    fig.add_trace(go.Scatter(x=x, y=feature_frame["zscore"], name="Z-Score"), row=4, col=1)
    fig.add_trace(go.Scatter(x=x, y=feature_frame["momentum"], name="Momentum"), row=4, col=1)
    if replay_state is not None:
        fill_x = [fill.timestamp for fill in replay_state.fills]
        pnl = []
        running_cash = 0.0
        running_pos = 0
        last_mid = feature_frame["mid_price"].iloc[0] if not feature_frame.empty else 0.0
        mids = dict(zip(feature_frame["timestamp"], feature_frame["mid_price"]))
        for fill in replay_state.fills:
            running_cash -= fill.quantity * fill.price
            running_pos += fill.quantity
            last_mid = mids.get(fill.timestamp, last_mid)
            pnl.append(running_cash + running_pos * last_mid)
        fig.add_trace(go.Scatter(x=fill_x, y=pnl, name="PnL"), row=5, col=1)
        fig.add_trace(go.Scatter(x=fill_x, y=[fill.quantity for fill in replay_state.fills], name="Fills"), row=5, col=1)
    fig.update_layout(height=1400, template="plotly_white", legend={"orientation": "h"})
    return fig


def export_product_html(feature_frame, trade_frame, output_path: str | Path, replay_state=None) -> Path:
    figure = build_product_figure(feature_frame, trade_frame, replay_state=replay_state)
    destination = Path(output_path)
    ensure_directory(destination.parent)
    figure.write_html(destination)
    return destination


def create_app(data_dir: str = "Round 0/data"):
    if dash_import_error is not None:  # pragma: no cover
        raise RuntimeError("Dash and Plotly are required for the dashboard") from dash_import_error
    prices, trades = load_dataset(data_dir)
    summary = summarize_market(prices, trades)
    products = available_products(prices)
    days = sorted(prices["day"].unique().tolist())
    app = Dash(__name__)
    app.layout = html.Div(
        [
            html.H1("Prosperity Research Dashboard"),
            html.Div(
                [
                    html.Label("Product"),
                    dcc.Dropdown(products, products[0], id="product"),
                    html.Label("Day"),
                    dcc.Dropdown(days, days[0], id="day"),
                    html.Label("Strategy"),
                    dcc.Dropdown(list(strategy_registry().keys()), "anchored", id="strategy"),
                ],
                style={"display": "grid", "gridTemplateColumns": "repeat(3, 220px)", "gap": "12px"},
            ),
            html.Pre(summary.to_string(index=False)),
            dcc.Graph(id="market-chart"),
        ]
    )

    @app.callback(Output("market-chart", "figure"), Input("product", "value"), Input("day", "value"), Input("strategy", "value"))
    def update_chart(product, day, strategy_name):
        price_slice, trade_slice = select_market_slice(prices, trades, product=product, day=day)
        feature_frame = add_trade_features(price_slice, trade_slice)
        strategy = strategy_registry()[strategy_name]
        replay_state = ReplayEngine().replay(price_slice, trade_slice, strategy)
        return build_product_figure(feature_frame, trade_slice, replay_state)

    return app


def run_dashboard(data_dir: str = "Round 0/data", host: str = "127.0.0.1", port: int = 8050, debug: bool = False):
    app = create_app(data_dir)
    app.run(host=host, port=port, debug=debug)
