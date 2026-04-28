"""Strategy interface and baseline strategy implementations.

This module keeps the research-side strategy surface intentionally small:

- `Strategy.run(snapshot, replay_state, config)` returns `OrderIntent` values.
- `strategy_registry()` exposes the built-in baselines used by the CLI and dashboard.

The baselines are deliberately lightweight so they can act as examples for
research and trader scaffolding rather than as production alpha.
"""

from __future__ import annotations

from dataclasses import dataclass

from .config import ProductConfig
from .market import microprice, spread
from .types import BookSnapshot, OrderIntent, ReplayState


class Strategy:
    def run(self, snapshot: BookSnapshot, replay_state: ReplayState, config: ProductConfig) -> list[OrderIntent]:
        raise NotImplementedError


@dataclass
class AnchoredMeanReversionStrategy(Strategy):
    edge: float = 1.0
    order_size: int = 5

    def run(self, snapshot: BookSnapshot, replay_state: ReplayState, config: ProductConfig) -> list[OrderIntent]:
        fair_value = config.fair_value if config.fair_value is not None else snapshot.mid_price
        orders: list[OrderIntent] = []
        ask = snapshot.ask_levels[0].price if snapshot.ask_levels else None
        bid = snapshot.bid_levels[0].price if snapshot.bid_levels else None
        if ask is not None and ask < fair_value - self.edge:
            orders.append(OrderIntent(snapshot.product, ask, self.order_size))
        if bid is not None and bid > fair_value + self.edge:
            orders.append(OrderIntent(snapshot.product, bid, -self.order_size))
        return orders


@dataclass
class InventoryAwareQuoteStrategy(Strategy):
    order_size: int = 3
    lean_per_unit: float = 0.2

    def run(self, snapshot: BookSnapshot, replay_state: ReplayState, config: ProductConfig) -> list[OrderIntent]:
        fair_value = config.fair_value if config.fair_value is not None else microprice(snapshot)
        inventory = replay_state.positions.get(snapshot.product, 0)
        lean = inventory * self.lean_per_unit
        current_spread = spread(snapshot) or 2.0
        buy_price = int(round(fair_value - current_spread / 2 - lean))
        sell_price = int(round(fair_value + current_spread / 2 - lean))
        return [
            OrderIntent(snapshot.product, buy_price, self.order_size),
            OrderIntent(snapshot.product, sell_price, -self.order_size),
        ]


@dataclass
class SpreadCaptureStrategy(Strategy):
    order_size: int = 2
    min_spread: float = 2.0
    join_offset: int = 0

    def run(self, snapshot: BookSnapshot, replay_state: ReplayState, config: ProductConfig) -> list[OrderIntent]:
        current_spread = spread(snapshot)
        if current_spread is None or current_spread < self.min_spread:
            return []
        inventory = replay_state.positions.get(snapshot.product, 0)
        if abs(inventory) >= config.position_limit:
            return []
        if not snapshot.bid_levels or not snapshot.ask_levels:
            return []
        buy_price = snapshot.bid_levels[0].price + self.join_offset
        sell_price = snapshot.ask_levels[0].price - self.join_offset
        if buy_price >= sell_price:
            return []
        max_buy = min(self.order_size, config.position_limit - inventory)
        max_sell = min(self.order_size, config.position_limit + inventory)
        orders: list[OrderIntent] = []
        if max_buy > 0:
            orders.append(OrderIntent(snapshot.product, buy_price, max_buy))
        if max_sell > 0:
            orders.append(OrderIntent(snapshot.product, sell_price, -max_sell))
        return orders


def strategy_registry() -> dict[str, Strategy]:
    return {
        "anchored": AnchoredMeanReversionStrategy(),
        "inventory": InventoryAwareQuoteStrategy(),
        "spread": SpreadCaptureStrategy(),
    }
