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
                indicators = self._update_tomatoes_indicators(
                    memory,
                    best_bid,
                    best_ask,
                    mid,
                    micro,
                )
                orders = self._trade_tomatoes(order_depth, position, indicators, mid, micro)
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
        indicators: Dict[str, float],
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
        fast_fair = indicators["fast_fair"]
        slow_fair = indicators["slow_fair"]
        trend_signal = indicators["trend_signal"]
        atr = indicators["atr14"]
        rsi = indicators["rsi14"]
        if atr is None or rsi is None:
            return orders

        low_vol = atr <= 13.5
        moderate_vol = atr <= 15.5
        oversold = rsi <= 30.0
        overbought = rsi >= 70.0
        deeply_oversold = rsi <= 25.0
        deeply_overbought = rsi >= 75.0
        strong_downtrend = trend_signal <= -0.8
        strong_uptrend = trend_signal >= 0.8

        buy_signal = oversold and moderate_vol and not strong_downtrend and spread >= 11
        sell_signal = overbought and moderate_vol and not strong_uptrend and spread >= 11
        strong_buy_signal = deeply_oversold and low_vol and not strong_downtrend
        strong_sell_signal = deeply_overbought and low_vol and not strong_uptrend

        if buy_signal:
            take_size = 8
            if strong_buy_signal:
                take_size = 14
            elif position < -10:
                take_size = 10
            quantity = min(buy_capacity, take_size, -order_depth.sell_orders[best_ask])
            if quantity > 0:
                orders.append(Order("TOMATOES", best_ask, quantity))
                buy_capacity -= quantity

        if sell_signal:
            take_size = 8
            if strong_sell_signal:
                take_size = 14
            elif position > 10:
                take_size = 10
            quantity = min(sell_capacity, take_size, order_depth.buy_orders[best_bid])
            if quantity > 0:
                orders.append(Order("TOMATOES", best_bid, -quantity))
                sell_capacity -= quantity

        exit_buy = position < 0 and (rsi <= 45.0 or best_ask <= fast_fair or position < -16)
        exit_sell = position > 0 and (rsi >= 55.0 or best_bid >= fast_fair or position > 16)

        if exit_buy and buy_capacity > 0:
            quantity = min(buy_capacity, max(4, min(10, -position)))
            price = min(best_bid + 1, int(math.floor(min(fast_fair, slow_fair) + 0.25 * atr)))
            if price < best_ask and quantity > 0:
                orders.append(Order("TOMATOES", price, quantity))
                buy_capacity -= quantity

        if exit_sell and sell_capacity > 0:
            quantity = min(sell_capacity, max(4, min(10, position)))
            price = max(best_ask - 1, int(math.ceil(max(fast_fair, slow_fair) - 0.25 * atr)))
            if price > best_bid and quantity > 0:
                orders.append(Order("TOMATOES", price, -quantity))
                sell_capacity -= quantity

        if position == 0:
            if buy_signal and buy_capacity > 0:
                quote = min(best_bid + 1, int(math.floor(fast_fair - 0.15 * atr)))
                quantity = min(buy_capacity, 6 if strong_buy_signal else 4)
                if quote < best_ask and quantity > 0:
                    orders.append(Order("TOMATOES", quote, quantity))
            elif sell_signal and sell_capacity > 0:
                quote = max(best_ask - 1, int(math.ceil(fast_fair + 0.15 * atr)))
                quantity = min(sell_capacity, 6 if strong_sell_signal else 4)
                if quote > best_bid and quantity > 0:
                    orders.append(Order("TOMATOES", quote, -quantity))

        return orders

    def _update_tomatoes_indicators(
        self,
        memory: Dict[str, object],
        best_bid: int,
        best_ask: int,
        mid: float,
        micro: float,
    ) -> Dict[str, float]:
        previous_fast = float(memory.get("tomatoes_fast_ema", mid))
        previous_slow = float(memory.get("tomatoes_slow_ema", mid))
        previous_mid = float(memory.get("tomatoes_prev_mid", mid))
        previous_trend = float(memory.get("tomatoes_trend_ema", 0.0))
        mid_history = [float(x) for x in memory.get("tomatoes_mid_history", [])]
        tr_history = [float(x) for x in memory.get("tomatoes_tr_history", [])]
        blended_mid = 0.65 * mid + 0.35 * micro
        fast_ema = previous_fast + 0.28 * (blended_mid - previous_fast)
        slow_ema = previous_slow + 0.10 * (blended_mid - previous_slow)
        short_term_reversion = 0.60 * (mid - previous_mid)
        fast_fair = fast_ema - short_term_reversion
        slow_fair = 0.65 * slow_ema + 0.35 * micro
        raw_trend = slow_ema - previous_slow
        trend_ema = previous_trend + 0.35 * (raw_trend - previous_trend)
        true_range = max(best_ask - best_bid, abs(best_ask - previous_mid), abs(best_bid - previous_mid))

        mid_history.append(mid)
        tr_history.append(float(true_range))
        if len(mid_history) > 20:
            mid_history = mid_history[-20:]
        if len(tr_history) > 20:
            tr_history = tr_history[-20:]

        atr14 = None
        rsi14 = None
        if len(tr_history) >= 14:
            atr14 = sum(tr_history[-14:]) / 14.0
        if len(mid_history) >= 15:
            deltas = [mid_history[i] - mid_history[i - 1] for i in range(len(mid_history) - 13, len(mid_history))]
            gains = [max(delta, 0.0) for delta in deltas]
            losses = [max(-delta, 0.0) for delta in deltas]
            avg_gain = sum(gains) / 14.0
            avg_loss = sum(losses) / 14.0
            if avg_loss == 0.0:
                rsi14 = 100.0 if avg_gain > 0.0 else 50.0
            else:
                rs = avg_gain / avg_loss
                rsi14 = 100.0 - (100.0 / (1.0 + rs))

        memory["tomatoes_prev_mid"] = mid
        memory["tomatoes_fast_ema"] = fast_ema
        memory["tomatoes_slow_ema"] = slow_ema
        memory["tomatoes_trend_ema"] = trend_ema
        memory["tomatoes_mid_history"] = mid_history
        memory["tomatoes_tr_history"] = tr_history
        return {
            "fast_fair": fast_fair,
            "slow_fair": slow_fair,
            "trend_signal": trend_ema,
            "atr14": atr14,
            "rsi14": rsi14,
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