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
            imbalance = self._book_imbalance(best_bid_volume, best_ask_volume)

            if product == "EMERALDS":
                fair_value = 10000.0
                orders = self._trade_emeralds(order_depth, position, fair_value, micro, imbalance)
            elif product == "TOMATOES":
                tomato_state = self._update_tomatoes_state(memory, mid, micro)
                orders = self._trade_tomatoes(order_depth, position, tomato_state, mid, micro, imbalance)
            else:
                orders = []

            result[product] = orders

        trader_data = self._dump_state(memory)
        conversions = 0
        return result, conversions, trader_data

    def _trade_emeralds(
        self, order_depth: OrderDepth, position: int, fair_value: float, micro: float, imbalance: float
    ) -> List[Order]:
        limit = POSITION_LIMITS["EMERALDS"]
        buy_capacity = limit - position
        sell_capacity = limit + position
        orders: List[Order] = []

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        signal = (micro - fair_value) + 2.0 * imbalance

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            should_buy = ask_price < fair_value or (position < 0 and ask_price == fair_value)
            should_buy = should_buy or (signal > 0.35 and ask_price <= fair_value + 1)
            if should_buy:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("EMERALDS", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            should_sell = bid_price > fair_value or (position > 0 and bid_price == fair_value)
            should_sell = should_sell or (signal < -0.35 and bid_price >= fair_value - 1)
            if should_sell:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("EMERALDS", bid_price, -quantity))
                    sell_capacity -= quantity

        if best_bid is not None and best_ask is not None and best_bid < best_ask:
            inventory_skew = int(round(position / 10.0))
            alpha_skew = 1 if signal > 0.2 else -1 if signal < -0.2 else 0
            buy_quote = min(int(fair_value - 1 - inventory_skew + alpha_skew), best_bid + 1)
            sell_quote = max(int(fair_value + 1 - inventory_skew + alpha_skew), best_ask - 1)

            if buy_quote < sell_quote:
                passive_size = 32
                if abs(position) > 25:
                    passive_size = 24
                if abs(position) > 45:
                    passive_size = 18
                if abs(position) > 65:
                    passive_size = 12
                if position < 80:
                    quantity = min(passive_size, buy_capacity)
                    if quantity > 0:
                        orders.append(Order("EMERALDS", buy_quote, quantity))
                        buy_capacity -= quantity
                if position > -80:
                    quantity = min(passive_size, sell_capacity)
                    if quantity > 0:
                        orders.append(Order("EMERALDS", sell_quote, -quantity))
                        sell_capacity -= quantity

        return orders

    def _trade_tomatoes(
        self,
        order_depth: OrderDepth,
        position: int,
        tomato_state: Dict[str, float],
        current_mid: float,
        micro: float,
        imbalance: float,
    ) -> List[Order]:
        limit = POSITION_LIMITS["TOMATOES"]
        buy_capacity = limit - position
        sell_capacity = limit + position
        orders: List[Order] = []

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders

        fast_fair = tomato_state["fast_fair"]
        slow_fair = tomato_state["slow_fair"]
        move = tomato_state["move"]
        vol = tomato_state["vol"]
        zscore = tomato_state["zscore"]
        inventory_scale = abs(position)
        spread = best_ask - best_bid

        # The strongest Round 0 tomato signal is local mean reversion after short spikes,
        # especially when microprice and imbalance point in the same direction.
        signal = 0.9 * (fast_fair - current_mid) + 0.8 * (micro - current_mid) + 2.2 * imbalance - 0.2 * move
        reversion_strength = abs(zscore) + abs(move) / max(1.0, vol)

        buy_edge = 2.2
        sell_edge = 2.2
        if vol > 1.8:
            buy_edge += 0.4
            sell_edge += 0.4
        if inventory_scale > 25:
            buy_edge += 0.5
            sell_edge += 0.5
        if inventory_scale > 45:
            buy_edge += 0.7
            sell_edge += 0.7
        if spread <= 8:
            buy_edge += 0.5
            sell_edge += 0.5
        elif spread >= 13:
            buy_edge -= 0.25
            sell_edge -= 0.25

        # Inventory-reducing trades stay easier, but avoid over-flattening too early.
        if position > 35:
            buy_edge += 0.8
            sell_edge -= 0.4
        elif position < -35:
            sell_edge += 0.8
            buy_edge -= 0.4

        if signal > 0.7:
            buy_edge -= 0.45
        elif signal < -0.7:
            sell_edge -= 0.45

        buy_edge = max(1.0, buy_edge)
        sell_edge = max(1.0, sell_edge)

        # Controlled inventory reduction near fair value, but only for genuinely large inventory.
        if position > 42 and best_bid >= slow_fair + 0.5:
            reduce_qty = min(sell_capacity, max(4, min(9, position - 34)))
            if reduce_qty > 0:
                orders.append(Order("TOMATOES", best_bid, -reduce_qty))
                sell_capacity -= reduce_qty
        elif position < -42 and best_ask <= slow_fair - 0.5:
            reduce_qty = min(buy_capacity, max(4, min(9, -position - 34)))
            if reduce_qty > 0:
                orders.append(Order("TOMATOES", best_ask, reduce_qty))
                buy_capacity -= reduce_qty

        aggressive_bonus = 0
        if reversion_strength > 2.2:
            aggressive_bonus = 2
        elif reversion_strength > 1.5:
            aggressive_bonus = 1

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fast_fair - buy_edge:
                quantity = min(ask_volume + aggressive_bonus, buy_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fast_fair + sell_edge:
                quantity = min(bid_volume + aggressive_bonus, sell_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", bid_price, -quantity))
                    sell_capacity -= quantity

        inventory_skew = 0.15 if inventory_scale <= 30 else 0.20
        reservation_price = slow_fair + 0.65 * (micro - current_mid) + 0.9 * imbalance - inventory_skew * position
        quote_gap = 2 if spread >= 12 else 3
        if spread >= 13 and inventory_scale <= 25:
            quote_gap = 1
        buy_quote = min(int(math.floor(reservation_price - quote_gap)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation_price + quote_gap)), best_ask - 1)

        if current_mid > fast_fair + 3:
            buy_quote -= 1
            sell_quote -= 1
        elif current_mid < fast_fair - 3:
            buy_quote += 1
            sell_quote += 1

        if buy_quote < sell_quote:
            base_passive_size = 14 if spread >= 13 and inventory_scale <= 20 else 9
            if inventory_scale > 38:
                base_passive_size = 5
            if inventory_scale > 58:
                base_passive_size = 3

            buy_passive_size = base_passive_size
            sell_passive_size = base_passive_size
            if signal > 0.7:
                buy_passive_size += 3
                sell_passive_size = max(1, sell_passive_size - 1)
            elif signal < -0.7:
                sell_passive_size += 3
                buy_passive_size = max(1, buy_passive_size - 1)
            if position > 26:
                buy_passive_size = max(0, buy_passive_size - 2)
                sell_passive_size += 1
            elif position < -26:
                sell_passive_size = max(0, sell_passive_size - 2)
                buy_passive_size += 1

            allow_buy = position < 60
            allow_sell = position > -60
            if position > 48:
                allow_buy = False
            if position < -48:
                allow_sell = False

            if allow_buy and buy_passive_size > 0:
                quantity = min(buy_passive_size, buy_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", buy_quote, quantity))
                    buy_capacity -= quantity
            if allow_sell and sell_passive_size > 0:
                quantity = min(sell_passive_size, sell_capacity)
                if quantity > 0:
                    orders.append(Order("TOMATOES", sell_quote, -quantity))
                    sell_capacity -= quantity

        return orders

    def _update_tomatoes_state(self, memory: Dict[str, float], mid: float, micro: float) -> Dict[str, float]:
        previous_fast = float(memory.get("tomatoes_fast_ema", mid))
        previous_slow = float(memory.get("tomatoes_slow_ema", mid))
        previous_mid = float(memory.get("tomatoes_prev_mid", mid))
        previous_vol = float(memory.get("tomatoes_vol_ema", 1.2))
        blended_mid = 0.65 * mid + 0.35 * micro
        fast_ema = previous_fast + 0.28 * (blended_mid - previous_fast)
        slow_ema = previous_slow + 0.10 * (blended_mid - previous_slow)
        move = mid - previous_mid
        vol_ema = previous_vol + 0.12 * (abs(move) - previous_vol)
        short_term_reversion = 0.72 * move
        regime_component = 0.35 * (slow_ema - mid)
        fast_fair = fast_ema - short_term_reversion + regime_component
        slow_fair = 0.65 * slow_ema + 0.35 * micro
        zscore = (mid - slow_ema) / max(1.0, vol_ema * 2.2)

        memory["tomatoes_prev_mid"] = mid
        memory["tomatoes_fast_ema"] = fast_ema
        memory["tomatoes_slow_ema"] = slow_ema
        memory["tomatoes_vol_ema"] = vol_ema
        return {
            "fast_fair": fast_fair,
            "slow_fair": slow_fair,
            "move": move,
            "vol": vol_ema,
            "zscore": zscore,
        }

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

    def _book_imbalance(self, best_bid_volume: int, best_ask_volume: int) -> float:
        total = best_bid_volume + best_ask_volume
        if total <= 0:
            return 0.0
        return (best_bid_volume - best_ask_volume) / total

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