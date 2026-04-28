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
                if abs(position) <= 8:
                    reserve_size = 4
                    second_buy_quote = buy_quote - 1
                    second_sell_quote = sell_quote + 1
                    if second_buy_quote < second_sell_quote and position < 70:
                        quantity = min(reserve_size, buy_capacity)
                        if quantity > 0:
                            orders.append(Order("EMERALDS", second_buy_quote, quantity))
                            buy_capacity -= quantity
                    if second_buy_quote < second_sell_quote and position > -70:
                        quantity = min(reserve_size, sell_capacity)
                        if quantity > 0:
                            orders.append(Order("EMERALDS", second_sell_quote, -quantity))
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
        signal_strength = abs(deviation)
        edge = 3.0
        if inventory_scale > 15:
            edge += 1.0
        if inventory_scale > 30:
            edge += 1.0
        if inventory_scale > 45:
            edge += 1.0
        if spread <= 10:
            edge += 1.0
        elif spread >= 13:
            edge -= 0.5

        downtrend = trend_signal <= -0.45
        uptrend = trend_signal >= 0.45
        favorable_buy_setup = spread >= 13 and deviation >= 2.5 and not downtrend
        favorable_sell_setup = spread >= 13 and deviation <= -2.5 and not uptrend
        elite_buy_setup = spread >= 13 and deviation >= 4.0 and inventory_scale <= 18 and not downtrend
        elite_sell_setup = spread >= 13 and deviation <= -4.0 and inventory_scale <= 18 and not uptrend

        # Take only clearly extreme dislocations; otherwise prefer passive spread capture.
        buy_edge = edge
        sell_edge = edge
        if deviation >= 3:
            buy_edge -= 0.5
        if deviation >= 5:
            buy_edge -= 1.0
        if deviation >= 7:
            buy_edge -= 1.0
        if deviation <= -3:
            sell_edge -= 0.5
        if deviation <= -5:
            sell_edge -= 1.0
        if deviation <= -7:
            sell_edge -= 1.0
        if downtrend:
            buy_edge += 1.5
        elif uptrend:
            sell_edge += 1.5
        buy_edge = max(1.0, buy_edge)
        sell_edge = max(1.0, sell_edge)

        # Unwind inventory aggressively once the market comes back near fair.
        if position > 20 and best_bid >= slow_fair - 1:
            reduce_qty = min(sell_capacity, max(5, min(12, position - 10)))
            if reduce_qty > 0:
                orders.append(Order("TOMATOES", best_bid, -reduce_qty))
                sell_capacity -= reduce_qty
        elif position < -20 and best_ask <= slow_fair + 1:
            reduce_qty = min(buy_capacity, max(5, min(12, -position - 10)))
            if reduce_qty > 0:
                orders.append(Order("TOMATOES", best_ask, reduce_qty))
                buy_capacity -= reduce_qty

        # Once the trade has worked, monetise smaller residual inventory a bit earlier.
        if 8 < position <= 20 and best_bid >= slow_fair + 1:
            trim_qty = min(sell_capacity, min(5, max(2, position - 6)))
            if trim_qty > 0:
                orders.append(Order("TOMATOES", best_bid, -trim_qty))
                sell_capacity -= trim_qty
        elif -20 <= position < -8 and best_ask <= slow_fair - 1:
            cover_qty = min(buy_capacity, min(5, max(2, -position - 6)))
            if cover_qty > 0:
                orders.append(Order("TOMATOES", best_ask, cover_qty))
                buy_capacity -= cover_qty

        # If inventory is fighting a very strong signal, correct hard.
        if deviation >= 6 and position < -6 and not uptrend:
            cover_qty = min(buy_capacity, max(4, min(10, -position // 2)))
            if cover_qty > 0:
                orders.append(Order("TOMATOES", best_ask, cover_qty))
                buy_capacity -= cover_qty
        elif deviation <= -6 and position > 6 and not downtrend:
            trim_qty = min(sell_capacity, max(4, min(10, position // 2)))
            if trim_qty > 0:
                orders.append(Order("TOMATOES", best_bid, -trim_qty))
                sell_capacity -= trim_qty

        buy_take_allowed = deviation >= 4 or position < -18 or favorable_buy_setup
        sell_take_allowed = deviation <= -4 or position > 18 or favorable_sell_setup

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if buy_take_allowed and ask_price <= fast_fair - buy_edge:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if sell_take_allowed and bid_price >= fast_fair + sell_edge:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", bid_price, -quantity))
                    sell_capacity -= quantity

        inventory_skew = 0.28 if inventory_scale <= 20 else 0.38
        if favorable_buy_setup or favorable_sell_setup:
            inventory_skew = max(0.18, inventory_skew - 0.06)
        reservation_price = (
            slow_fair
            + 0.50 * (micro - current_mid)
            + 0.35 * deviation
            + 1.10 * trend_signal
            - inventory_skew * position
        )
        quote_gap = 4 if spread <= 10 else 2
        if spread >= 13:
            quote_gap = 1
        buy_quote = min(int(math.floor(reservation_price - quote_gap)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation_price + quote_gap)), best_ask - 1)

        if current_mid > fast_fair + 2:
            buy_quote -= 1
            sell_quote -= 1
        elif current_mid < fast_fair - 2:
            buy_quote += 1
            sell_quote += 1

        if buy_quote < sell_quote:
            passive_size = 16 if spread >= 13 and inventory_scale <= 20 else 10
            if inventory_scale > 25:
                passive_size = 7
            if inventory_scale > 40:
                passive_size = 4
            if favorable_buy_setup or favorable_sell_setup:
                passive_size += 3
            if elite_buy_setup or elite_sell_setup:
                passive_size += 3

            buy_passive_size = passive_size
            sell_passive_size = passive_size
            if deviation >= 3:
                buy_passive_size += 5
                sell_passive_size = max(0, sell_passive_size - 4)
            elif deviation <= -3:
                sell_passive_size += 5
                buy_passive_size = max(0, buy_passive_size - 4)
            if downtrend:
                buy_passive_size = max(0, buy_passive_size - 5)
                sell_passive_size += 3
            elif uptrend:
                sell_passive_size = max(0, sell_passive_size - 5)
                buy_passive_size += 3
            if position > 15:
                buy_passive_size = max(0, buy_passive_size - 4)
                sell_passive_size += 4
            elif position < -15:
                sell_passive_size = max(0, sell_passive_size - 4)
                buy_passive_size += 4
            if favorable_buy_setup:
                buy_passive_size += 3
                sell_passive_size = max(0, sell_passive_size - 2)
            if favorable_sell_setup:
                sell_passive_size += 3
                buy_passive_size = max(0, buy_passive_size - 2)
            if elite_buy_setup:
                buy_passive_size += 4
            if elite_sell_setup:
                sell_passive_size += 4

            buy_inventory_limit = 54 if elite_buy_setup else 48 if favorable_buy_setup else 42
            sell_inventory_limit = -54 if elite_sell_setup else -48 if favorable_sell_setup else -42
            allow_buy = position < buy_inventory_limit
            allow_sell = position > sell_inventory_limit
            if downtrend and position > 8:
                allow_buy = False
            if uptrend and position < -8:
                allow_sell = False
            if position > 26:
                allow_buy = False
            if position < -26:
                allow_sell = False

            if allow_buy and buy_passive_size > 0:
                if spread >= 13 and inventory_scale <= 30:
                    front_ratio = 0.75 if elite_buy_setup else 0.65
                    front_qty = max(1, int(round(buy_passive_size * front_ratio)))
                    back_qty = max(0, buy_passive_size - front_qty)
                    first_buy_quote = min(buy_quote, best_bid + 1)
                    second_buy_quote = min(first_buy_quote - 1, best_bid)
                    quantity = min(front_qty, buy_capacity)
                    if quantity > 0:
                        orders.append(Order("TOMATOES", first_buy_quote, quantity))
                        buy_capacity -= quantity
                    if back_qty > 0 and second_buy_quote < sell_quote:
                        quantity = min(back_qty, buy_capacity)
                        if quantity > 0:
                            orders.append(Order("TOMATOES", second_buy_quote, quantity))
                            buy_capacity -= quantity
                else:
                    quantity = min(buy_passive_size, buy_capacity)
                    if quantity > 0:
                        orders.append(Order("TOMATOES", buy_quote, quantity))
                        buy_capacity -= quantity
            if allow_sell and sell_passive_size > 0:
                if spread >= 13 and inventory_scale <= 30:
                    front_ratio = 0.75 if elite_sell_setup else 0.65
                    front_qty = max(1, int(round(sell_passive_size * front_ratio)))
                    back_qty = max(0, sell_passive_size - front_qty)
                    first_sell_quote = max(sell_quote, best_ask - 1)
                    second_sell_quote = max(first_sell_quote + 1, best_ask)
                    quantity = min(front_qty, sell_capacity)
                    if quantity > 0:
                        orders.append(Order("TOMATOES", first_sell_quote, -quantity))
                        sell_capacity -= quantity
                    if back_qty > 0 and buy_quote < second_sell_quote:
                        quantity = min(back_qty, sell_capacity)
                        if quantity > 0:
                            orders.append(Order("TOMATOES", second_sell_quote, -quantity))
                            sell_capacity -= quantity
                else:
                    quantity = min(sell_passive_size, sell_capacity)
                    if quantity > 0:
                        orders.append(Order("TOMATOES", sell_quote, -quantity))
                        sell_capacity -= quantity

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