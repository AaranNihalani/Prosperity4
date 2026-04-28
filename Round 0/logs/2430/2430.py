from typing import Dict, List
import json
import importlib.util
import math
from pathlib import Path

try:
    from datamodel import Order, OrderDepth, TradingState
except ModuleNotFoundError:
    datamodel_path = Path(__file__).with_name("datamodel.py")
    spec = importlib.util.spec_from_file_location("datamodel", datamodel_path)
    datamodel = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(datamodel)
    Order = datamodel.Order
    OrderDepth = datamodel.OrderDepth
    TradingState = datamodel.TradingState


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
                fast_fair, slow_fair, trend_signal = self._update_tomatoes_fair(memory, mid, micro)
                orders = self._trade_tomatoes(order_depth, position, fast_fair, slow_fair, trend_signal, mid, micro)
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
            inventory_skew = int(round(position / 13.0))
            buy_quote = min(int(fair_value - 1 - inventory_skew), best_bid + 1)
            sell_quote = max(int(fair_value + 1 - inventory_skew), best_ask - 1)

            if buy_quote < sell_quote:
                passive_size = 18 if abs(position) <= 20 else 14
                if abs(position) > 40:
                    passive_size = 10
                if position < 74:
                    quantity = min(passive_size, buy_capacity)
                    if quantity > 0:
                        orders.append(Order("EMERALDS", buy_quote, quantity))
                        buy_capacity -= quantity
                if position > -74:
                    quantity = min(passive_size, sell_capacity)
                    if quantity > 0:
                        orders.append(Order("EMERALDS", sell_quote, -quantity))
                        sell_capacity -= quantity

        return orders

    def _trade_tomatoes(
        self,
        order_depth: OrderDepth,
        position: int,
        fast_fair: float,
        slow_fair: float,
        trend_signal: float,
        current_mid: float,
        micro: float,
    ) -> List[Order]:
        limit = POSITION_LIMITS["TOMATOES"]
        buy_capacity = limit - position
        sell_capacity = limit + position
        orders: List[Order] = []

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders

        inventory_scale = abs(position)
        spread = best_ask - best_bid
        deviation = slow_fair - current_mid
        downtrend = trend_signal <= -0.45
        uptrend = trend_signal >= 0.45
        signal = deviation + 1.2 * trend_signal + 0.35 * (micro - current_mid)
        strong_buy = signal >= 3.5 and not downtrend
        strong_sell = signal <= -3.5 and not uptrend
        trend_buy = trend_signal >= 0.7 and deviation >= 0.5
        trend_sell = trend_signal <= -0.7 and deviation <= -0.5
        reversion_buy = deviation >= 4.0 and trend_signal > -0.4
        reversion_sell = deviation <= -4.0 and trend_signal < 0.4

        buy_mode = strong_buy or trend_buy or reversion_buy
        sell_mode = strong_sell or trend_sell or reversion_sell

        if buy_mode:
            take_size = 8
            if strong_buy:
                take_size = 16
            elif reversion_buy:
                take_size = 12
            quantity = min(buy_capacity, take_size)
            ask_volume = -order_depth.sell_orders[best_ask]
            quantity = min(quantity, ask_volume)
            if quantity > 0:
                orders.append(Order("TOMATOES", best_ask, quantity))
                buy_capacity -= quantity

        if sell_mode:
            take_size = 8
            if strong_sell:
                take_size = 16
            elif reversion_sell:
                take_size = 12
            quantity = min(sell_capacity, take_size)
            bid_volume = order_depth.buy_orders[best_bid]
            quantity = min(quantity, bid_volume)
            if quantity > 0:
                orders.append(Order("TOMATOES", best_bid, -quantity))
                sell_capacity -= quantity

        # Exit inventory with simpler passive logic than the old market-making style.
        exit_bias = 0.6 * trend_signal + 0.25 * deviation
        if position > 0:
            exit_quote = max(best_ask - 1, int(math.ceil(max(fast_fair, slow_fair) - 0.5 * position + exit_bias)))
            exit_size = min(sell_capacity, 10 if position < 20 else 16)
            if strong_sell:
                exit_size = min(sell_capacity, exit_size + 6)
            if exit_quote > best_bid and exit_size > 0:
                orders.append(Order("TOMATOES", exit_quote, -exit_size))
        elif position < 0:
            exit_quote = min(best_bid + 1, int(math.floor(min(fast_fair, slow_fair) - 0.5 * position + exit_bias)))
            exit_size = min(buy_capacity, 10 if position > -20 else 16)
            if strong_buy:
                exit_size = min(buy_capacity, exit_size + 6)
            if exit_quote < best_ask and exit_size > 0:
                orders.append(Order("TOMATOES", exit_quote, exit_size))
        else:
            # In neutral inventory, keep one small quote on the favored side only.
            if buy_mode and buy_capacity > 0:
                quote = min(best_bid + 1, int(math.floor(slow_fair - 1 + 0.4 * deviation)))
                quantity = min(buy_capacity, 6)
                if quote < best_ask and quantity > 0:
                    orders.append(Order("TOMATOES", quote, quantity))
            elif sell_mode and sell_capacity > 0:
                quote = max(best_ask - 1, int(math.ceil(slow_fair + 1 + 0.4 * deviation)))
                quantity = min(sell_capacity, 6)
                if quote > best_bid and quantity > 0:
                    orders.append(Order("TOMATOES", quote, -quantity))

        return orders

    def _update_tomatoes_fair(self, memory: Dict[str, float], mid: float, micro: float):
        previous_fast = float(memory.get("tomatoes_fast_ema", mid))
        previous_slow = float(memory.get("tomatoes_slow_ema", mid))
        previous_mid = float(memory.get("tomatoes_prev_mid", mid))
        previous_trend = float(memory.get("tomatoes_trend_ema", 0.0))
        blended_mid = 0.65 * mid + 0.35 * micro
        fast_ema = previous_fast + 0.28 * (blended_mid - previous_fast)
        slow_ema = previous_slow + 0.10 * (blended_mid - previous_slow)
        short_term_reversion = 0.60 * (mid - previous_mid)
        fast_fair = fast_ema - short_term_reversion
        slow_fair = 0.65 * slow_ema + 0.35 * micro
        raw_trend = slow_ema - previous_slow
        trend_ema = previous_trend + 0.35 * (raw_trend - previous_trend)

        memory["tomatoes_prev_mid"] = mid
        memory["tomatoes_fast_ema"] = fast_ema
        memory["tomatoes_slow_ema"] = slow_ema
        memory["tomatoes_trend_ema"] = trend_ema
        return fast_fair, slow_fair, trend_ema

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