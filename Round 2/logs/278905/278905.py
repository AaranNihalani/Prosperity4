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
PEPPER_CARRY_PRIOR = 0.001


class Trader:
    def bid(self):
        return 1500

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
                orders = self._trade_pepper(order_depth, position, fair, state_metrics, state.timestamp)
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
        ret2 = state_metrics["ret2"]
        rsi7 = state_metrics["rsi7"]
        buy_edge = 3.0
        sell_edge = 3.0
        if spread >= 17:
            buy_edge -= 0.5
            sell_edge -= 0.5
        if position > 22:
            buy_edge += 1.0
        elif position < -22:
            sell_edge += 1.0
        rsi_bias = max(-1.0, min(1.0, (50.0 - rsi7) / 18.0))
        strong_buy = zscore <= -1.6 and ret2 <= -4.0 and rsi7 <= 38.0
        strong_sell = zscore >= 1.6 and ret2 >= 4.0 and rsi7 >= 62.0
        if strong_buy:
            buy_edge -= 1.0
        if strong_sell:
            sell_edge -= 1.0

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

        inventory_skew = 0.24 if abs(position) <= 20 else 0.38
        reservation = fair - inventory_skew * position
        quote_gap = 1 if spread >= 15 else 2
        if zscore <= -1.5 or micro_gap >= 1.0 or ret1 < 0:
            reservation += 0.8
        elif zscore >= 1.5 or micro_gap <= -1.0 or ret1 > 0:
            reservation -= 0.8
        reservation += 0.6 * rsi_bias
        if strong_buy:
            reservation += 1.2
            quote_gap = max(1, quote_gap - 1)
        elif strong_sell:
            reservation -= 1.2
            quote_gap = max(1, quote_gap - 1)

        buy_quote = min(int(math.floor(reservation - quote_gap)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + quote_gap)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = 28 if spread >= 15 else 18
            sell_size = 28 if spread >= 15 else 18
            favored_buy = strong_buy or zscore <= -1.25 or micro_gap >= 1.0 or ret1 < 0
            favored_sell = strong_sell or zscore >= 1.25 or micro_gap <= -1.0 or ret1 > 0
            if zscore <= -1.25:
                buy_size += 4
                sell_size = max(0, sell_size - 3)
            elif zscore >= 1.25:
                sell_size += 4
                buy_size = max(0, buy_size - 3)
            if strong_buy:
                buy_size += 8
                sell_size = max(0, sell_size - 6)
            elif strong_sell:
                sell_size += 8
                buy_size = max(0, buy_size - 6)
            if rsi_bias > 0.35:
                buy_size += 3
                sell_size = max(0, sell_size - 2)
            elif rsi_bias < -0.35:
                sell_size += 3
                buy_size = max(0, buy_size - 2)
            if position > 16:
                buy_size = max(0, buy_size - 6)
                sell_size += 3
            elif position < -16:
                sell_size = max(0, sell_size - 6)
                buy_size += 3

            primary_buy = buy_size
            reload_buy = 0
            primary_sell = sell_size
            reload_sell = 0

            if spread >= 17:
                reload_buy = 8 if favored_buy else 5
                reload_sell = 8 if favored_sell else 5
                primary_buy += 6 if favored_buy else 2
                primary_sell += 6 if favored_sell else 2

            if position < 64 and primary_buy > 0:
                quantity = min(primary_buy, buy_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", buy_quote, quantity))
                    buy_capacity -= quantity
            if (
                position < 64
                and reload_buy > 0
                and spread >= 17
                and buy_quote + 1 < sell_quote
            ):
                quantity = min(reload_buy, buy_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", buy_quote - 1, quantity))
                    buy_capacity -= quantity

            if position > -64 and primary_sell > 0:
                quantity = min(primary_sell, sell_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", sell_quote, -quantity))
                    sell_capacity -= quantity
            if (
                position > -64
                and reload_sell > 0
                and spread >= 17
                and sell_quote - 1 > buy_quote
            ):
                quantity = min(reload_sell, sell_capacity)
                if quantity > 0:
                    orders.append(Order("ASH_COATED_OSMIUM", sell_quote + 1, -quantity))
                    sell_capacity -= quantity

        return orders

    def _trade_pepper(
        self,
        order_depth: OrderDepth,
        position: int,
        fair: float,
        state_metrics: Dict[str, float],
        timestamp: int,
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
        residual_error = state_metrics["residual_error"]

        core_target = self._pepper_core_target(timestamp, state_metrics["mid"], fair)
        max_target = min(limit, core_target + 6)

        core_buy_need = max(0, min(buy_capacity, core_target - position))
        if core_buy_need > 0:
            urgency_premium = 10.0 if timestamp <= 120000 else 7.0
            if deviation >= 1.5:
                urgency_premium += 1.0
            for ask_price in sorted(order_depth.sell_orders):
                ask_volume = -order_depth.sell_orders[ask_price]
                if ask_price <= fair + urgency_premium:
                    quantity = min(ask_volume, buy_capacity, core_buy_need)
                    if quantity > 0:
                        orders.append(Order("INTARIAN_PEPPER_ROOT", ask_price, quantity))
                        buy_capacity -= quantity
                        core_buy_need -= quantity
                if core_buy_need <= 0 or buy_capacity <= 0:
                    break

        buy_edge = 0.5
        sell_edge = 1.0
        if spread >= 14:
            buy_edge -= 0.25
            sell_edge -= 0.25
        if position > core_target + 10:
            buy_edge += 1.0
        elif position < core_target - 20:
            sell_edge += 0.75

        soft_floor = max(0, core_target - 6)
        sell_trade_capacity = max(0, position - soft_floor)

        if position > core_target + 12 and best_bid >= fair:
            reduce_qty = min(sell_trade_capacity, max(6, min(18, position - core_target)))
            if reduce_qty > 0:
                orders.append(Order("INTARIAN_PEPPER_ROOT", best_bid, -reduce_qty))
                sell_capacity -= reduce_qty
                sell_trade_capacity -= reduce_qty
        elif position < core_target - 16 and best_ask <= fair + 2:
            refill_qty = min(buy_capacity, max(8, min(22, core_target - position)))
            if refill_qty > 0:
                orders.append(Order("INTARIAN_PEPPER_ROOT", best_ask, refill_qty))
                buy_capacity -= refill_qty

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge and position < max_target:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge:
                quantity = min(bid_volume, sell_trade_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", bid_price, -quantity))
                    sell_capacity -= quantity
                    sell_trade_capacity -= quantity

        residual_position = position - core_target
        inventory_skew = 0.05 if abs(residual_position) <= 16 else 0.10
        reservation = fair - inventory_skew * residual_position
        reservation += 0.50 * micro_gap
        reservation -= 0.10 * ret1
        if deviation >= 1.5:
            reservation += 0.8
        elif deviation <= -1.5:
            reservation -= 0.8

        buy_quote = best_bid + 1 if reservation >= best_bid + 1 else int(math.floor(reservation))
        sell_quote = best_ask - 1 if reservation <= best_ask - 1 else int(math.ceil(reservation))
        buy_quote = min(buy_quote, best_ask - 1)
        sell_quote = max(sell_quote, best_bid + 1)

        if buy_quote < sell_quote:
            buy_size = 58 if spread >= 14 else 38
            sell_size = 30 if spread >= 14 else 18
            if deviation >= 1.5:
                buy_size += 10
                sell_size = max(0, sell_size - 4)
            elif deviation <= -1.5:
                sell_size += 8
                buy_size = max(0, buy_size - 4)
            if residual_error > 1.0:
                buy_size += 4
            elif residual_error < -1.0:
                sell_size += 4
            if position > core_target + 10:
                buy_size = max(0, buy_size - 12)
                sell_size += 6
            elif position < core_target - 18:
                sell_size = max(0, sell_size - 10)
                buy_size += 8

            if position < max_target and buy_size > 0:
                quantity = min(buy_size, buy_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", buy_quote, quantity))
                    buy_capacity -= quantity
            if position > soft_floor and sell_size > 0:
                quantity = min(sell_size, sell_trade_capacity)
                if quantity > 0:
                    orders.append(Order("INTARIAN_PEPPER_ROOT", sell_quote, -quantity))
                    sell_capacity -= quantity
                    sell_trade_capacity -= quantity

        return orders

    def _update_osmium_state(self, memory: Dict[str, float], mid: float, micro: float):
        previous_mid = float(memory.get("osmium_prev_mid", mid))
        previous_ret1 = float(memory.get("osmium_prev_ret1", 0.0))
        previous_slow = float(memory.get("osmium_slow_ema", OSMIUM_ANCHOR))
        previous_abs_dev = float(memory.get("osmium_abs_dev", 4.0))
        previous_gain = float(memory.get("osmium_avg_gain", 0.0))
        previous_loss = float(memory.get("osmium_avg_loss", 0.0))

        micro_gap = micro - mid
        ret1 = mid - previous_mid
        ret2 = ret1 + previous_ret1
        slow_ema = previous_slow + 0.10 * (mid - previous_slow)
        abs_dev = previous_abs_dev + 0.10 * (abs(mid - slow_ema) - previous_abs_dev)
        denom = max(2.0, abs_dev * 1.6)
        zscore = (mid - slow_ema) / denom
        gain = max(ret1, 0.0)
        loss = max(-ret1, 0.0)
        avg_gain = previous_gain + (gain - previous_gain) / 7.0
        avg_loss = previous_loss + (loss - previous_loss) / 7.0
        if avg_loss <= 1e-9:
            rsi7 = 100.0 if avg_gain > 0.0 else 50.0
        else:
            rs = avg_gain / avg_loss
            rsi7 = 100.0 - 100.0 / (1.0 + rs)

        fair = (
            0.55 * OSMIUM_ANCHOR
            + 0.45 * slow_ema
            + 0.90 * micro_gap
            - 0.65 * ret1
            - 0.90 * zscore
        )
        memory["osmium_prev_mid"] = mid
        memory["osmium_prev_ret1"] = ret1
        memory["osmium_slow_ema"] = slow_ema
        memory["osmium_abs_dev"] = abs_dev
        memory["osmium_avg_gain"] = avg_gain
        memory["osmium_avg_loss"] = avg_loss

        return fair, {
            "zscore": zscore,
            "micro_gap": micro_gap,
            "ret1": ret1,
            "ret2": ret2,
            "rsi7": rsi7,
        }

    def _update_pepper_state(self, memory: Dict[str, float], timestamp: int, mid: float, micro: float):
        opening_mid = float(memory.get("pepper_open_mid", mid))
        if "pepper_open_mid" not in memory:
            memory["pepper_open_mid"] = mid
            opening_mid = mid

        previous_mid = float(memory.get("pepper_prev_mid", mid))
        previous_slope = float(memory.get("pepper_carry_slope", PEPPER_CARRY_PRIOR))
        realized_slope = previous_slope
        if timestamp > 0:
            realized_slope = max(0.0, min(0.0012, (mid - opening_mid) / timestamp))
        slope_alpha = 0.35 if timestamp <= 30000 else 0.08
        carry_slope = previous_slope + slope_alpha * (realized_slope - previous_slope)

        base_fair = opening_mid + carry_slope * timestamp
        raw_residual = mid - base_fair
        previous_residual = float(memory.get("pepper_residual", raw_residual))

        alpha = 0.30 if timestamp <= 20000 else 0.08
        residual = previous_residual + alpha * (raw_residual - previous_residual)
        micro_gap = micro - mid
        ret1 = mid - previous_mid

        fair = base_fair + residual + 0.70 * micro_gap - 0.18 * ret1

        memory["pepper_carry_slope"] = carry_slope
        memory["pepper_residual"] = residual
        memory["pepper_prev_mid"] = mid

        return fair, {
            "mid": mid,
            "base_fair": base_fair,
            "carry_slope": carry_slope,
            "residual": residual,
            "residual_error": raw_residual - residual,
            "micro_gap": micro_gap,
            "ret1": ret1,
        }

    def _pepper_core_target(self, timestamp: int, mid: float, fair: float) -> int:
        target = 76 if timestamp <= 850000 else 70
        if fair - mid >= 2.0:
            target += 2
        elif fair - mid <= -2.0:
            target -= 6
        return max(60, min(80, target))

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