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


POSITION_LIMITS = {
    "ASH_COATED_OSMIUM": 80,
    "INTARIAN_PEPPER_ROOT": 80,
}

OSMIUM_ANCHOR = 10000.0
PEPPER_PATH_BASE = 10000.0
PEPPER_PATH_SLOPE = 1.0 / 1000.0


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
            micro = self._microprice(best_bid, best_bid_volume, best_ask, best_ask_volume)

            if product == "ASH_COATED_OSMIUM":
                fair, state_metrics = self._update_osmium_state(memory, mid, micro)
                orders = self._trade_osmium(order_depth, position, fair, state_metrics)
            elif product == "INTARIAN_PEPPER_ROOT":
                fair, state_metrics = self._update_pepper_state(memory, state.timestamp, mid, micro)
                orders = self._trade_pepper(order_depth, position, fair, state_metrics)
            else:
                orders = []

            result[product] = orders

        return result, 0, self._dump_state(memory)

    def _trade_osmium(
        self,
        order_depth: OrderDepth,
        position: int,
        fair: float,
        state_metrics: Dict[str, float],
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS["ASH_COATED_OSMIUM"]
        buy_capacity = limit - position
        sell_capacity = limit + position

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders

        spread = best_ask - best_bid
        zscore = state_metrics["zscore"]
        micro_gap = state_metrics["micro_gap"]
        ret1 = state_metrics["ret1"]

        buy_edge = 3.0
        sell_edge = 3.0
        if spread >= 17:
            buy_edge -= 0.5
            sell_edge -= 0.5
        if position > 20:
            buy_edge += 1.0
        elif position < -20:
            sell_edge += 1.0

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", bid_price, -quantity))
                    sell_capacity -= quantity

        inventory_skew = 0.22 if abs(position) <= 20 else 0.34
        reservation = fair - inventory_skew * position
        quote_gap = 2 if spread >= 15 else 3
        if zscore <= -1.5 or micro_gap >= 1.0 or ret1 < 0:
            reservation += 0.8
        elif zscore >= 1.5 or micro_gap <= -1.0 or ret1 > 0:
            reservation -= 0.8

        buy_quote = min(int(math.floor(reservation - quote_gap)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + quote_gap)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = 16 if spread >= 15 else 11
            sell_size = 16 if spread >= 15 else 11
            if zscore <= -1.25:
                buy_size += 4
                sell_size = max(0, sell_size - 3)
            elif zscore >= 1.25:
                sell_size += 4
                buy_size = max(0, buy_size - 3)
            if position > 18:
                buy_size = max(0, buy_size - 6)
                sell_size += 3
            elif position < -18:
                sell_size = max(0, sell_size - 6)
                buy_size += 3

            if position < 55 and buy_size > 0:
                quantity = min(buy_size, buy_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", buy_quote, quantity))
                    buy_capacity -= quantity
            if position > -55 and sell_size > 0:
                quantity = min(sell_size, sell_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", sell_quote, -quantity))
                    sell_capacity -= quantity

        return orders

    def _trade_pepper(
        self,
        order_depth: OrderDepth,
        position: int,
        fair: float,
        state_metrics: Dict[str, float],
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS["INTARIAN_PEPPER_ROOT"]
        buy_capacity = limit - position
        sell_capacity = limit + position

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders

        spread = best_ask - best_bid
        deviation = fair - state_metrics["mid"]
        micro_gap = state_metrics["micro_gap"]
        ret1 = state_metrics["ret1"]
        offset_error = state_metrics["offset_error"]

        buy_edge = 2.0
        sell_edge = 2.0
        if spread >= 14:
            buy_edge -= 0.5
            sell_edge -= 0.5
        if position > 22:
            buy_edge += 1.0
        elif position < -22:
            sell_edge += 1.0

        if position > 18 and best_bid >= fair - 1:
            reduce_qty = min(sell_capacity, max(5, min(12, position - 8)))
            if reduce_qty > 0:
                orders.append(Order("INTARIAN_PEPPER_ROOT", best_bid, -reduce_qty))
                sell_capacity -= reduce_qty
        elif position < -18 and best_ask <= fair + 1:
            reduce_qty = min(buy_capacity, max(5, min(12, -position - 8)))
            if reduce_qty > 0:
                orders.append(Order("INTARIAN_PEPPER_ROOT", best_ask, reduce_qty))
                buy_capacity -= reduce_qty

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", bid_price, -quantity))
                    sell_capacity -= quantity

        inventory_skew = 0.18 if abs(position) <= 20 else 0.28
        reservation = fair - inventory_skew * position
        reservation += 0.45 * micro_gap
        reservation -= 0.20 * ret1
        if deviation >= 2.0:
            reservation += 0.6
        elif deviation <= -2.0:
            reservation -= 0.6

        quote_gap = 1 if spread >= 13 else 2
        buy_quote = min(int(math.floor(reservation - quote_gap)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + quote_gap)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = 18 if spread >= 13 else 12
            sell_size = 18 if spread >= 13 else 12
            if deviation >= 2.5:
                buy_size += 5
                sell_size = max(0, sell_size - 4)
            elif deviation <= -2.5:
                sell_size += 5
                buy_size = max(0, buy_size - 4)
            if offset_error > 2.0:
                buy_size += 2
                sell_size = max(0, sell_size - 1)
            elif offset_error < -2.0:
                sell_size += 2
                buy_size = max(0, buy_size - 1)
            if position > 20:
                buy_size = max(0, buy_size - 7)
                sell_size += 4
            elif position < -20:
                sell_size = max(0, sell_size - 7)
                buy_size += 4

            if position < 60 and buy_size > 0:
                quantity = min(buy_size, buy_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", buy_quote, quantity))
                    buy_capacity -= quantity
            if position > -60 and sell_size > 0:
                quantity = min(sell_size, sell_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", sell_quote, -quantity))
                    sell_capacity -= quantity

        return orders

    def _update_osmium_state(self, memory: Dict[str, float], mid: float, micro: float):
        previous_mid = float(memory.get("osmium_prev_mid", mid))
        previous_slow = float(memory.get("osmium_slow_ema", OSMIUM_ANCHOR))
        previous_abs_dev = float(memory.get("osmium_abs_dev", 4.0))

        micro_gap = micro - mid
        ret1 = mid - previous_mid
        slow_ema = previous_slow + 0.10 * (mid - previous_slow)
        abs_dev = previous_abs_dev + 0.10 * (abs(mid - slow_ema) - previous_abs_dev)
        denom = max(2.0, abs_dev * 1.6)
        zscore = (mid - slow_ema) / denom

        fair = (
            0.55 * OSMIUM_ANCHOR
            + 0.45 * slow_ema
            + 0.90 * micro_gap
            - 0.65 * ret1
            - 0.90 * zscore
        )

        memory["osmium_prev_mid"] = mid
        memory["osmium_slow_ema"] = slow_ema
        memory["osmium_abs_dev"] = abs_dev

        return fair, {
            "zscore": zscore,
            "micro_gap": micro_gap,
            "ret1": ret1,
        }

    def _update_pepper_state(self, memory: Dict[str, float], timestamp: int, mid: float, micro: float):
        reference = PEPPER_PATH_BASE + PEPPER_PATH_SLOPE * timestamp
        raw_offset = mid - reference
        previous_offset = float(memory.get("pepper_offset", raw_offset))
        previous_mid = float(memory.get("pepper_prev_mid", mid))

        # Learn the day's level quickly early on, then stabilise.
        alpha = 0.35 if timestamp <= 5000 else 0.08
        offset = previous_offset + alpha * (raw_offset - previous_offset)
        fair = reference + offset
        micro_gap = micro - mid
        ret1 = mid - previous_mid
        offset_error = raw_offset - offset

        adjusted_fair = fair + 0.75 * micro_gap - 0.35 * ret1

        memory["pepper_offset"] = offset
        memory["pepper_prev_mid"] = mid

        return adjusted_fair, {
            "mid": mid,
            "reference": reference,
            "offset": offset,
            "offset_error": offset_error,
            "micro_gap": micro_gap,
            "ret1": ret1,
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

    def _microprice(self, best_bid: int, best_bid_volume: int, best_ask: int, best_ask_volume: int) -> float:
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
        return payload if isinstance(payload, dict) else {}

    def _dump_state(self, memory: Dict[str, float]) -> str:
        return json.dumps(memory, separators=(",", ":"))