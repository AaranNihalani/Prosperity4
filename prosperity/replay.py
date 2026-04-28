"""Chronological replay engine for Prosperity-style order lifecycle testing.

The engine models one-iteration order behavior:

- crossing fills execute immediately against displayed quotes
- residual quantity can receive passive same-iteration fills
- unfilled remainder is cancelled before the next iteration
- side-level aggregate volume is validated against the position limit first
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

import pandas as pd

from .config import ProductConfig, default_product_config
from .data import snapshots_from_prices, trades_from_frame
from .types import FillEvent, OrderIntent, RejectedOrder, ReplayState


def validate_position_limits(
    current_position: int, orders: list[OrderIntent], position_limit: int
) -> tuple[list[OrderIntent], list[RejectedOrder]]:
    buys = [order for order in orders if order.quantity > 0]
    sells = [order for order in orders if order.quantity < 0]
    accepted: list[OrderIntent] = []
    rejected: list[RejectedOrder] = []
    if sum(order.quantity for order in buys) <= position_limit - current_position:
        accepted.extend(buys)
    elif buys:
        rejected.append(RejectedOrder(buys[0].product, 0, "buy position limit exceeded", tuple(buys)))
    if sum(abs(order.quantity) for order in sells) <= position_limit + current_position:
        accepted.extend(sells)
    elif sells:
        rejected.append(RejectedOrder(sells[0].product, 0, "sell position limit exceeded", tuple(sells)))
    return accepted, rejected


class ReplayEngine:
    def __init__(self, product_configs: dict[str, ProductConfig] | None = None):
        self.product_configs = product_configs or {}

    def product_config(self, product: str) -> ProductConfig:
        return self.product_configs.get(product, default_product_config(product))

    def replay(
        self,
        prices: pd.DataFrame,
        trades: pd.DataFrame,
        strategy,
        *,
        initial_state: ReplayState | None = None,
    ) -> ReplayState:
        state = initial_state or ReplayState(timestamp=0)
        latest_mids: dict[str, float] = {}
        trade_lookup: dict[tuple[int, int, str, int], list] = defaultdict(list)
        for trade in trades_from_frame(trades):
            trade_lookup[(trade.round_id, trade.day, trade.product, trade.timestamp)].append(trade)

        for snapshot in snapshots_from_prices(prices):
            state.timestamp = snapshot.timestamp
            latest_mids[snapshot.product] = snapshot.mid_price
            orders = strategy.run(snapshot, replace(state), self.product_config(snapshot.product))
            accepted_orders, rejected = validate_position_limits(
                state.positions.get(snapshot.product, 0),
                orders,
                self.product_config(snapshot.product).position_limit,
            )
            for rejection in rejected:
                state.rejected_orders.append(
                    RejectedOrder(snapshot.product, snapshot.timestamp, rejection.reason, rejection.orders)
                )
            for order in accepted_orders:
                self._apply_order(state, snapshot, trade_lookup, order)
            state.marked_pnl = self._mark_to_market(state, latest_mids)
        state.diagnostics["fill_count"] = float(len(state.fills))
        state.diagnostics["reject_count"] = float(len(state.rejected_orders))
        return state

    def _apply_order(self, state: ReplayState, snapshot, trade_lookup, order: OrderIntent) -> None:
        remaining = abs(order.quantity)
        side = 1 if order.quantity > 0 else -1
        if side > 0:
            for level in snapshot.ask_levels:
                if order.price < level.price or remaining <= 0:
                    break
                traded = min(remaining, level.volume)
                self._book_fill(state, order.product, snapshot.timestamp, level.price, traded, "take", side)
                remaining -= traded
        else:
            for level in snapshot.bid_levels:
                if order.price > level.price or remaining <= 0:
                    break
                traded = min(remaining, level.volume)
                self._book_fill(state, order.product, snapshot.timestamp, level.price, traded, "take", side)
                remaining -= traded
        if remaining <= 0:
            return
        cfg = self.product_config(order.product)
        trade_volume = sum(trade.quantity for trade in trade_lookup[(snapshot.round_id, snapshot.day, order.product, snapshot.timestamp)])
        passive_fill = min(remaining, max(0, int(round(trade_volume * cfg.passive_fill_fraction))))
        if passive_fill > 0:
            self._book_fill(state, order.product, snapshot.timestamp, order.price, passive_fill, "make", side)

    def _book_fill(
        self, state: ReplayState, product: str, timestamp: int, price: int, quantity: int, liquidity: str, side: int
    ) -> None:
        signed_qty = quantity * side
        state.positions[product] = state.positions.get(product, 0) + signed_qty
        state.cash -= signed_qty * price
        state.fills.append(FillEvent(product, timestamp, price, signed_qty, liquidity))

    def _mark_to_market(self, state: ReplayState, latest_mids: dict[str, float]) -> float:
        inventory_value = sum(pos * latest_mids.get(symbol, 0.0) for symbol, pos in state.positions.items())
        return state.cash + inventory_value
