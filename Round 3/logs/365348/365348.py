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
    "HYDROGEL_PACK": 200,
    "VELVETFRUIT_EXTRACT": 200,
    "VEV_4000": 300,
    "VEV_4500": 300,
    "VEV_5000": 300,
    "VEV_5100": 300,
    "VEV_5200": 300,
    "VEV_5300": 300,
    "VEV_5400": 300,
    "VEV_5500": 300,
    "VEV_6000": 300,
    "VEV_6500": 300,
}

HYDROGEL_ANCHOR = 10000.0
CURRENT_TTE = 5.0 / 365.0
STRIKE_VOL = {
    4000: 0.05,
    4500: 0.08,
    5000: 0.233,
    5100: 0.228,
    5200: 0.233,
    5300: 0.237,
    5400: 0.221,
    5500: 0.240,
    6000: 0.405,
    6500: 0.616,
}


class Trader:
    def run(self, state: TradingState):
        memory = self._load_state(state.traderData)
        result: Dict[str, List[Order]] = {}

        product_metrics: Dict[str, Dict[str, float]] = {}
        fairs: Dict[str, float] = {}

        for product, order_depth in state.order_depths.items():
            best_bid, best_bid_volume = self._best_bid(order_depth)
            best_ask, best_ask_volume = self._best_ask(order_depth)
            if best_bid is None or best_ask is None:
                continue
            mid = 0.5 * (best_bid + best_ask)
            micro = self._microprice(best_bid, best_bid_volume, best_ask, best_ask_volume)
            if product == "HYDROGEL_PACK":
                fair, metrics = self._update_hydrogel_state(memory, mid, micro)
            elif product == "VELVETFRUIT_EXTRACT":
                fair, metrics = self._update_velvet_state(memory, mid, micro)
            else:
                continue
            fairs[product] = fair
            product_metrics[product] = metrics

        option_delta = self._option_portfolio_delta(state.position, fairs.get("VELVETFRUIT_EXTRACT"))

        for product, order_depth in state.order_depths.items():
            position = state.position.get(product, 0)
            if product == "HYDROGEL_PACK" and product in fairs:
                orders = self._trade_hydrogel(order_depth, position, fairs[product], product_metrics[product])
            elif product == "VELVETFRUIT_EXTRACT" and product in fairs:
                orders = self._trade_velvet(order_depth, position, fairs[product], product_metrics[product], option_delta)
            elif product.startswith("VEV_") and fairs.get("VELVETFRUIT_EXTRACT") is not None:
                orders = self._trade_voucher(order_depth, product, position, fairs["VELVETFRUIT_EXTRACT"])
            else:
                orders = []
            result[product] = orders

        return result, 0, self._dump_state(memory)

    def _trade_hydrogel(
        self,
        order_depth: OrderDepth,
        position: int,
        fair: float,
        metrics: Dict[str, float],
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS["HYDROGEL_PACK"]
        buy_capacity = limit - position
        sell_capacity = limit + position

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        spread = best_ask - best_bid
        imbalance = metrics["imbalance"]
        micro_gap = metrics["micro_gap"]
        ret1 = metrics["ret1"]
        zscore = metrics["zscore"]

        buy_edge = 3.5
        sell_edge = 3.5
        if spread >= 16:
            buy_edge -= 0.5
            sell_edge -= 0.5
        if zscore <= -1.7:
            buy_edge -= 0.8
        elif zscore >= 1.7:
            sell_edge -= 0.8

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("HYDROGEL_PACK", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("HYDROGEL_PACK", bid_price, -quantity))
                    sell_capacity -= quantity

        reservation = fair - 0.14 * position + 4.0 * micro_gap - 1.4 * imbalance - 0.15 * ret1
        buy_quote = min(int(math.floor(reservation - 2)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + 2)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = 32 if spread >= 16 else 18
            sell_size = 32 if spread >= 16 else 18
            if zscore <= -1.2:
                buy_size += 8
                sell_size = max(0, sell_size - 4)
            elif zscore >= 1.2:
                sell_size += 8
                buy_size = max(0, buy_size - 4)
            if position > 60:
                buy_size = max(0, buy_size - 10)
                sell_size += 6
            elif position < -60:
                sell_size = max(0, sell_size - 10)
                buy_size += 6
            if buy_size > 0 and position < 160:
                q = min(buy_size, buy_capacity)
                if q > 0:
                    orders.append(Order("HYDROGEL_PACK", buy_quote, q))
            if sell_size > 0 and position > -160:
                q = min(sell_size, sell_capacity)
                if q > 0:
                    orders.append(Order("HYDROGEL_PACK", sell_quote, -q))

        return orders

    def _trade_velvet(
        self,
        order_depth: OrderDepth,
        position: int,
        fair: float,
        metrics: Dict[str, float],
        option_delta: float,
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS["VELVETFRUIT_EXTRACT"]
        target_position = int(round(-0.45 * option_delta))
        target_position = max(-limit, min(limit, target_position))
        buy_capacity = limit - position
        sell_capacity = limit + position

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        spread = best_ask - best_bid
        imbalance = metrics["imbalance"]
        micro_gap = metrics["micro_gap"]
        ret1 = metrics["ret1"]
        zscore = metrics["zscore"]

        buy_edge = 1.2
        sell_edge = 1.2
        if zscore <= -1.5:
            buy_edge -= 0.4
        elif zscore >= 1.5:
            sell_edge -= 0.4

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge and position < target_position + 40:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge and position > target_position - 40:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", bid_price, -quantity))
                    sell_capacity -= quantity

        reservation = fair - 0.05 * (position - target_position) + 1.6 * micro_gap - 0.8 * imbalance - 0.08 * ret1
        buy_quote = min(int(math.floor(reservation - 1)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + 1)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = 22 if spread >= 5 else 14
            sell_size = 22 if spread >= 5 else 14
            if target_position - position > 25:
                buy_size += 10
                sell_size = max(0, sell_size - 4)
            elif position - target_position > 25:
                sell_size += 10
                buy_size = max(0, buy_size - 4)
            if buy_size > 0:
                q = min(buy_size, buy_capacity)
                if q > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", buy_quote, q))
            if sell_size > 0:
                q = min(sell_size, sell_capacity)
                if q > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", sell_quote, -q))

        return orders

    def _trade_voucher(
        self,
        order_depth: OrderDepth,
        product: str,
        position: int,
        velvet_fair: float,
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS[product]
        buy_capacity = limit - position
        sell_capacity = limit + position
        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders
        spread = best_ask - best_bid
        strike = int(product.split("_")[1])
        fair = self._voucher_fair(velvet_fair, strike)

        buy_edge = 1.5 if strike in {5000, 5100, 5200, 5300, 5400, 5500} else 1.0
        sell_edge = buy_edge

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order(product, ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order(product, bid_price, -quantity))
                    sell_capacity -= quantity

        inventory_skew = 0.03 if strike < 5500 else 0.02
        reservation = fair - inventory_skew * position
        quote_gap = 1 if spread >= 2 else 0
        buy_quote = min(int(math.floor(reservation - quote_gap)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + quote_gap)), best_ask - 1)
        if buy_quote < sell_quote:
            size = 36 if strike in {5000, 5100, 5200, 5300, 5400, 5500} else 20
            if position < 200 and buy_capacity > 0:
                q = min(size, buy_capacity)
                if q > 0:
                    orders.append(Order(product, buy_quote, q))
            if position > -200 and sell_capacity > 0:
                q = min(size, sell_capacity)
                if q > 0:
                    orders.append(Order(product, sell_quote, -q))
        return orders

    def _update_hydrogel_state(self, memory: Dict[str, float], mid: float, micro: float):
        previous_mid = float(memory.get("hyd_prev_mid", mid))
        previous_slow = float(memory.get("hyd_slow_ema", HYDROGEL_ANCHOR))
        previous_abs_dev = float(memory.get("hyd_abs_dev", 5.0))
        prev_imb = float(memory.get("hyd_prev_imb", 0.0))

        micro_gap = micro - mid
        ret1 = mid - previous_mid
        slow_ema = previous_slow + 0.08 * (mid - previous_slow)
        abs_dev = previous_abs_dev + 0.10 * (abs(mid - slow_ema) - previous_abs_dev)
        denom = max(3.0, abs_dev * 1.6)
        zscore = (mid - slow_ema) / denom
        imbalance = 0.0 if micro_gap == 0 else max(-1.0, min(1.0, micro_gap / 8.0))
        fair = 0.45 * HYDROGEL_ANCHOR + 0.55 * slow_ema + 1.2 * micro_gap - 0.35 * ret1 - 0.35 * zscore - 1.2 * (imbalance - prev_imb)

        memory["hyd_prev_mid"] = mid
        memory["hyd_slow_ema"] = slow_ema
        memory["hyd_abs_dev"] = abs_dev
        memory["hyd_prev_imb"] = imbalance
        return fair, {"micro_gap": micro_gap, "ret1": ret1, "zscore": zscore, "imbalance": imbalance}

    def _update_velvet_state(self, memory: Dict[str, float], mid: float, micro: float):
        previous_mid = float(memory.get("ve_prev_mid", mid))
        previous_slow = float(memory.get("ve_slow_ema", mid))
        previous_abs_dev = float(memory.get("ve_abs_dev", 3.0))
        prev_imb = float(memory.get("ve_prev_imb", 0.0))

        micro_gap = micro - mid
        ret1 = mid - previous_mid
        slow_ema = previous_slow + 0.06 * (mid - previous_slow)
        abs_dev = previous_abs_dev + 0.12 * (abs(mid - slow_ema) - previous_abs_dev)
        denom = max(1.5, abs_dev * 1.8)
        zscore = (mid - slow_ema) / denom
        imbalance = 0.0 if micro_gap == 0 else max(-1.0, min(1.0, micro_gap / 3.0))
        fair = slow_ema + 1.1 * micro_gap - 0.18 * ret1 - 0.10 * zscore - 0.6 * (imbalance - prev_imb)

        memory["ve_prev_mid"] = mid
        memory["ve_slow_ema"] = slow_ema
        memory["ve_abs_dev"] = abs_dev
        memory["ve_prev_imb"] = imbalance
        return fair, {"micro_gap": micro_gap, "ret1": ret1, "zscore": zscore, "imbalance": imbalance}

    def _voucher_fair(self, spot: float, strike: int) -> float:
        if strike <= 4500:
            return max(spot - strike, 0.0)
        sigma = STRIKE_VOL[strike]
        return self._bs_call(spot, strike, CURRENT_TTE, sigma)

    def _bs_call(self, spot: float, strike: int, tte: float, sigma: float) -> float:
        intrinsic = max(spot - strike, 0.0)
        if intrinsic == 0.0 and strike >= 6000:
            return 0.5
        if tte <= 0.0 or sigma <= 1e-9:
            return intrinsic
        d1 = (math.log(spot / strike) + 0.5 * sigma * sigma * tte) / (sigma * math.sqrt(tte))
        d2 = d1 - sigma * math.sqrt(tte)
        return spot * self._norm_cdf(d1) - strike * self._norm_cdf(d2)

    def _norm_cdf(self, x: float) -> float:
        return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

    def _option_portfolio_delta(self, positions: Dict[str, int], spot: float | None) -> float:
        if spot is None:
            return 0.0
        total = 0.0
        for product, pos in positions.items():
            if not product.startswith("VEV_"):
                continue
            strike = int(product.split("_")[1])
            total += pos * self._voucher_delta(spot, strike)
        return total

    def _voucher_delta(self, spot: float, strike: int) -> float:
        if strike <= 4500:
            return 1.0 if spot > strike else 0.0
        sigma = STRIKE_VOL[strike]
        if CURRENT_TTE <= 0.0 or sigma <= 1e-9:
            return 1.0 if spot > strike else 0.0
        d1 = (math.log(spot / strike) + 0.5 * sigma * sigma * CURRENT_TTE) / (sigma * math.sqrt(CURRENT_TTE))
        return self._norm_cdf(d1)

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