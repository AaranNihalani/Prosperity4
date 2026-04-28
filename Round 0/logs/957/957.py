from datamodel import Order, OrderDepth, TradingState
from typing import Dict, List
import json
import math


POSITION_LIMITS = {"EMERALDS": 80, "TOMATOES": 80}


class Trader:
    def bid(self):
        return 15

    def run(self, state: TradingState):
        memory = self._load_state(state.traderData)
        result: Dict[str, List[Order]] = {}

        for product, order_depth in state.order_depths.items():
            position = state.position.get(product, 0)
            best_bid, best_bid_volume = self._best_bid(order_depth)
            best_ask, best_ask_volume = self._best_ask(order_depth)

            if best_bid is None or best_ask is None:
                result[product] = []
                continue

            mid = 0.5 * (best_bid + best_ask)
            micro = self._microprice(order_depth, best_bid, best_bid_volume, best_ask, best_ask_volume)

            if product == "EMERALDS":
                fair_value = 10000.0
                orders = self._trade_emeralds(order_depth, position, fair_value)
            elif product == "TOMATOES":
                fair_value = self._update_tomatoes_fair(memory, mid, micro)
                orders = self._trade_tomatoes(order_depth, position, fair_value, mid)
            else:
                orders = []

            result[product] = orders

        trader_data = self._dump_state(memory)
        conversions = 0
        return result, conversions, trader_data

    def _trade_emeralds(self, order_depth: OrderDepth, position: int, fair_value: float) -> List[Order]:
        limit = POSITION_LIMITS["EMERALDS"]
        buy_capacity = limit - position
        sell_capacity = limit + position
        orders: List[Order] = []

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price < fair_value or (position < 0 and ask_price == fair_value):
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("EMERALDS", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price > fair_value or (position > 0 and bid_price == fair_value):
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("EMERALDS", bid_price, -quantity))
                    sell_capacity -= quantity

        if best_bid is not None and best_ask is not None and best_bid < best_ask:
            inventory_skew = int(round(position / 16.0))
            buy_quote = min(int(fair_value - 1 - inventory_skew), best_bid + 1)
            sell_quote = max(int(fair_value + 1 - inventory_skew), best_ask - 1)

            if buy_quote < sell_quote:
                passive_size = 12
                if position < 60:
                    quantity = min(passive_size, buy_capacity)
                    if quantity > 0:
                        orders.append(Order("EMERALDS", buy_quote, quantity))
                        buy_capacity -= quantity
                if position > -60:
                    quantity = min(passive_size, sell_capacity)
                    if quantity > 0:
                        orders.append(Order("EMERALDS", sell_quote, -quantity))
                        sell_capacity -= quantity

        return orders

    def _trade_tomatoes(
        self,
        order_depth: OrderDepth,
        position: int,
        fair_value: float,
        current_mid: float,
    ) -> List[Order]:
        limit = POSITION_LIMITS["TOMATOES"]
        buy_capacity = limit - position
        sell_capacity = limit + position
        orders: List[Order] = []

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders

        edge = 2.0
        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair_value - edge:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair_value + edge:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", bid_price, -quantity))
                    sell_capacity -= quantity

        reservation_price = fair_value - 0.12 * position
        buy_quote = min(int(math.floor(reservation_price - 2)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation_price + 2)), best_ask - 1)

        if current_mid > fair_value + 3:
            buy_quote -= 1
            sell_quote -= 1
        elif current_mid < fair_value - 3:
            buy_quote += 1
            sell_quote += 1

        if buy_quote < sell_quote:
            passive_size = 8
            if position < 65:
                quantity = min(passive_size, buy_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", buy_quote, quantity))
                    buy_capacity -= quantity
            if position > -65:
                quantity = min(passive_size, sell_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", sell_quote, -quantity))
                    sell_capacity -= quantity

        return orders

    def _update_tomatoes_fair(self, memory: Dict[str, float], mid: float, micro: float) -> float:
        previous_ema = float(memory.get("tomatoes_ema", mid))
        previous_mid = float(memory.get("tomatoes_prev_mid", mid))
        blended_mid = 0.65 * mid + 0.35 * micro
        ema = previous_ema + 0.18 * (blended_mid - previous_ema)
        short_term_reversion = 0.55 * (mid - previous_mid)
        fair_value = ema - short_term_reversion

        memory["tomatoes_prev_mid"] = mid
        memory["tomatoes_ema"] = ema
        return fair_value

    def _best_bid(self, order_depth: OrderDepth):
        if not order_depth.buy_orders:
            return None, 0
        price = max(order_depth.buy_orders)
        return price, order_depth.buy_orders[price]

    def _best_ask(self, order_depth: OrderDepth):
        if not order_depth.sell_orders:
            return None, 0
        price = min(order_depth.sell_orders)
        return price, -order_depth.sell_orders[price]

    def _microprice(
        self,
        order_depth: OrderDepth,
        best_bid: int,
        best_bid_volume: int,
        best_ask: int,
        best_ask_volume: int,
    ) -> float:
        total = best_bid_volume + best_ask_volume
        if total <= 0:
            return 0.5 * (best_bid + best_ask)
        return (best_ask * best_bid_volume + best_bid * best_ask_volume) / total

    def _load_state(self, trader_data: str) -> Dict[str, float]:
        if not trader_data:
            return {}
        try:
            payload = json.loads(trader_data)
        except Exception:
            return {}
        if isinstance(payload, dict):
            return payload
        return {}

    def _dump_state(self, memory: Dict[str, float]) -> str:
        return json.dumps(memory, separators=(",", ":"))