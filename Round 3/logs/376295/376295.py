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
VOUCHER_STRIKES = [4000, 4500, 5000, 5100, 5200, 5300, 5400, 5500, 6000, 6500]
HIST_EXTRINSIC = {
    4000: 2.0,
    4500: 3.0,
    5000: 4.9,
    5100: 16.6,
    5200: 46.7,
    5300: 46.9,
    5400: 15.7,
    5500: 6.6,
    6000: 0.5,
    6500: 0.5,
}
WIDTH_PRIOR = {
    (5000, 5100): 88.0,
    (5100, 5200): 72.0,
    (5200, 5300): 49.0,
    (5300, 5400): 31.0,
    (5400, 5500): 9.0,
    (5500, 6000): 6.0,
}
GENERIC_VOL = {
    4000: 0.08,
    4500: 0.10,
    5000: 0.24,
    5100: 0.24,
    5200: 0.25,
    5300: 0.25,
    5400: 0.27,
    5500: 0.28,
    6000: 0.35,
    6500: 0.45,
}
VOUCHER_MAX_LONG = {
    "VEV_4000": 0,
    "VEV_4500": 0,
    "VEV_5000": 100,
    "VEV_5100": 240,
    "VEV_5200": 220,
    "VEV_5300": 150,
    "VEV_5400": 0,
    "VEV_5500": 0,
    "VEV_6000": 0,
    "VEV_6500": 0,
}
VOUCHER_MAX_SHORT = {
    "VEV_4000": 0,
    "VEV_4500": 0,
    "VEV_5000": 0,
    "VEV_5100": 20,
    "VEV_5200": 0,
    "VEV_5300": 0,
    "VEV_5400": 0,
    "VEV_5500": 0,
    "VEV_6000": 0,
    "VEV_6500": 0,
}
DISABLED_PRODUCTS = {"VEV_4000", "VEV_4500", "VEV_5400", "VEV_5500", "VEV_6000", "VEV_6500"}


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
            memory.setdefault(f"open_{product}", mid)
            micro = self._microprice(best_bid, best_bid_volume, best_ask, best_ask_volume)
            if product == "HYDROGEL_PACK":
                fair, metrics = self._update_hydrogel_state(memory, mid, micro)
            elif product == "VELVETFRUIT_EXTRACT":
                fair, metrics = self._update_velvet_state(memory, mid, micro)
            else:
                continue
            fairs[product] = fair
            product_metrics[product] = metrics

        voucher_fairs = self._compute_voucher_fairs(state.order_depths, fairs.get("VELVETFRUIT_EXTRACT"))
        option_delta = self._option_portfolio_delta(state.position, fairs.get("VELVETFRUIT_EXTRACT"))
        velvet_open = float(memory.get("open_VELVETFRUIT_EXTRACT", fairs.get("VELVETFRUIT_EXTRACT", 0.0)))
        velvet_mid = fairs.get("VELVETFRUIT_EXTRACT", velvet_open)
        velvet_delta = velvet_mid - velvet_open
        regime_bullish = state.timestamp >= 2000 and velvet_delta > 0.0
        regime_strong_bull = state.timestamp >= 5000 and velvet_delta > 4.0
        regime_bearish = state.timestamp >= 10000 and velvet_delta < 0.0

        for product, order_depth in state.order_depths.items():
            position = state.position.get(product, 0)
            if product == "HYDROGEL_PACK" and product in fairs:
                orders = self._trade_hydrogel(
                    order_depth,
                    position,
                    fairs[product],
                    product_metrics[product],
                    state.timestamp,
                    float(memory.get("open_HYDROGEL_PACK", fairs[product])),
                )
            elif product == "VELVETFRUIT_EXTRACT" and product in fairs:
                orders = self._trade_velvet(
                    order_depth,
                    position,
                    fairs[product],
                    product_metrics[product],
                    option_delta,
                    velvet_open,
                    state.timestamp,
                    regime_bullish,
                    regime_strong_bull,
                    regime_bearish,
                )
            elif product == "VEV_5200" and product in voucher_fairs:
                orders = self._trade_voucher_5200(
                    order_depth,
                    position,
                    voucher_fairs[product],
                    float(memory.get("open_VEV_5200", voucher_fairs[product])),
                    state.timestamp,
                    regime_bearish,
                )
            elif product.startswith("VEV_") and product in voucher_fairs and product not in DISABLED_PRODUCTS:
                orders = self._trade_voucher(order_depth, product, position, voucher_fairs[product], regime_bearish)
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
        timestamp: int,
        opening_mid: float,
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
        current_mid = 0.5 * (best_bid + best_ask)
        drift_bear = current_mid <= opening_mid + 12.0 and metrics["ret1"] <= 0.0
        late_comfort = 120
        if timestamp >= 85000:
            late_comfort = 0
        elif timestamp >= 70000:
            late_comfort = 40

        buy_edge = 4.5
        sell_edge = 4.5
        if spread >= 16:
            buy_edge -= 0.3
            sell_edge -= 0.3
        if zscore <= -1.7:
            buy_edge -= 0.6
        elif zscore >= 1.7:
            sell_edge -= 0.6
        if drift_bear:
            buy_edge += 0.8
            sell_edge -= 1.0
        if timestamp >= 70000:
            buy_edge += 0.6
            sell_edge += 0.6

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge and position < late_comfort and not drift_bear:
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("HYDROGEL_PACK", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge and position > -late_comfort:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("HYDROGEL_PACK", bid_price, -quantity))
                    sell_capacity -= quantity

        if drift_bear and position > -100:
            q = min(20, sell_capacity, order_depth.buy_orders[best_bid])
            if q > 0:
                orders.append(Order("HYDROGEL_PACK", best_bid, -q))
                sell_capacity -= q

        # Lock in gains once a favorable short inventory is in profit instead of waiting for the clock.
        unrealized_short_edge = max(0.0, opening_mid - current_mid)
        if position < -40 and unrealized_short_edge >= 18.0:
            q = min((-position) // 3, buy_capacity, -order_depth.sell_orders[best_ask], 24)
            if q > 0:
                orders.append(Order("HYDROGEL_PACK", best_ask, q))
                buy_capacity -= q
        elif position > 40 and current_mid >= fair - 2.0:
            q = min(position // 3, sell_capacity, order_depth.buy_orders[best_bid], 24)
            if q > 0:
                orders.append(Order("HYDROGEL_PACK", best_bid, -q))
                sell_capacity -= q

        if timestamp >= 70000:
            if position > late_comfort:
                q = min(position - late_comfort, sell_capacity, order_depth.buy_orders[best_bid], 28 if timestamp < 85000 else 40)
                if q > 0:
                    orders.append(Order("HYDROGEL_PACK", best_bid, -q))
                    sell_capacity -= q
            elif position < -late_comfort:
                q = min((-position) - late_comfort, buy_capacity, -order_depth.sell_orders[best_ask], 28 if timestamp < 85000 else 40)
                if q > 0:
                    orders.append(Order("HYDROGEL_PACK", best_ask, q))
                    buy_capacity -= q

        reservation = fair - 0.12 * position + 3.2 * micro_gap - 1.1 * imbalance - 0.12 * ret1
        if drift_bear:
            reservation -= 5.0
        buy_quote = min(int(math.floor(reservation - 2)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + 2)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = 28 if spread >= 16 else 18
            sell_size = 28 if spread >= 16 else 18
            if zscore <= -1.2:
                buy_size += 8
                sell_size = max(0, sell_size - 4)
            elif zscore >= 1.2:
                sell_size += 8
                buy_size = max(0, buy_size - 4)
            if position > max(80, late_comfort):
                buy_size = max(0, buy_size - 12)
                sell_size += 8
            elif position < -max(80, late_comfort):
                sell_size = max(0, sell_size - 12)
                buy_size += 8
            if drift_bear:
                buy_size = max(0, buy_size - 10)
                sell_size += 12
            if timestamp >= 70000 and position >= late_comfort:
                buy_size = 0
            if timestamp >= 70000 and position <= -late_comfort:
                sell_size = 0
            if buy_size > 0 and position < min(150, late_comfort if timestamp >= 70000 else 150):
                q = min(buy_size, buy_capacity)
                if q > 0:
                    orders.append(Order("HYDROGEL_PACK", buy_quote, q))
            if sell_size > 0 and position > -min(150, late_comfort if timestamp >= 70000 else 150):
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
        opening_mid: float,
        timestamp: int,
        regime_bullish: bool,
        regime_strong_bull: bool,
        regime_bearish: bool,
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS["VELVETFRUIT_EXTRACT"]
        target_position = int(round(-0.04 * option_delta))
        if regime_bullish:
            current_mid = 0.5 * (self._best_bid(order_depth)[0] + self._best_ask(order_depth)[0])
            dip = opening_mid - current_mid
            if dip >= 15:
                target_position = max(target_position, 40)
            if dip >= 35:
                target_position = max(target_position, 80)
        if regime_strong_bull:
            target_position = max(target_position, 30)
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
        current_mid = 0.5 * (best_bid + best_ask)

        buy_edge = 2.5
        sell_edge = 2.5
        if zscore <= -1.5:
            buy_edge -= 0.4
        elif zscore >= 1.5:
            sell_edge -= 0.4
        if regime_bearish:
            buy_edge += 0.6
            sell_edge -= 0.6

        if regime_bearish:
            target_position = min(target_position, -20 if timestamp < 60000 else -5)

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge and position < target_position + (10 if regime_bearish else 20):
                quantity = min(ask_volume, buy_capacity)
                if quantity > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge and position > target_position - 20:
                quantity = min(bid_volume, sell_capacity)
                if quantity > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", bid_price, -quantity))
                    sell_capacity -= quantity

        reservation = fair - 0.025 * (position - target_position) + 1.0 * micro_gap - 0.4 * imbalance - 0.05 * ret1
        if regime_bearish:
            reservation -= 1.5
        buy_quote = min(int(math.floor(reservation - 1)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + 1)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = 10 if spread >= 5 else 6
            sell_size = 8 if spread >= 5 else 4
            if regime_bullish:
                sell_size = max(0, sell_size - 4)
            if regime_bearish:
                buy_size = max(0, buy_size - 2)
                sell_size += 3
            if target_position - position > 20:
                buy_size += 6
                sell_size = max(0, sell_size - 4)
            elif position - target_position > 20:
                sell_size += 6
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
        fair: float,
        regime_bearish: bool,
    ) -> List[Order]:
        orders: List[Order] = []
        max_long = VOUCHER_MAX_LONG[product]
        max_short = VOUCHER_MAX_SHORT[product]
        buy_capacity = max_long - position
        sell_capacity = max_short + position
        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders
        spread = best_ask - best_bid
        strike = int(product.split("_")[1])
        if buy_capacity <= 0 and sell_capacity <= 0:
            return orders

        if strike in {5000, 5100}:
            buy_edge = 4.0 if spread <= 4 else 5.0
            sell_edge = 6.0 if spread <= 4 else 7.0
            quote_size = 30 if strike == 5100 else 12
            inventory_skew = 0.025
        elif strike == 5300:
            buy_edge = 3.5 if spread <= 2 else 4.5
            sell_edge = 8.0 if spread <= 2 else 9.0
            quote_size = 18
            inventory_skew = 0.04
        else:
            return orders

        regime_buy_scale = 1.0
        regime_sell_boost = 0.0
        if regime_bearish:
            if strike == 5100:
                regime_buy_scale = 0.65
                regime_sell_boost = 0.8
            elif strike == 5300:
                regime_buy_scale = 0.75
                regime_sell_boost = 0.5
            else:
                regime_buy_scale = 1.0
                regime_sell_boost = 0.0
            buy_edge += 0.5
            sell_edge -= regime_sell_boost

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

        reservation = fair - inventory_skew * position
        if regime_bearish:
            reservation -= 0.75 if strike == 5100 else 0.25
        quote_gap = 1 if spread >= 2 else 0
        buy_quote = min(int(math.floor(reservation - quote_gap)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + quote_gap)), best_ask - 1)
        if buy_quote < sell_quote:
            if buy_capacity > 0 and quote_size > 0:
                q = min(max(1, int(quote_size * regime_buy_scale)), buy_capacity)
                if q > 0:
                    orders.append(Order(product, buy_quote, q))
            if sell_capacity > 0 and quote_size > 0 and max_short > 0:
                q = min(max(4, quote_size // 2), sell_capacity)
                if q > 0:
                    orders.append(Order(product, sell_quote, -q))
        return orders

    def _trade_voucher_5200(
        self,
        order_depth: OrderDepth,
        position: int,
        fair: float,
        opening_mid: float,
        timestamp: int,
        regime_bearish: bool,
    ) -> List[Order]:
        orders: List[Order] = []
        best_bid, bid_size = self._best_bid(order_depth)
        best_ask, ask_size = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders

        current_mid = 0.5 * (best_bid + best_ask)
        band = 10.0
        flatten_band = 4.0
        step = 24
        late_start = 70000
        late_clip = 35
        max_long = VOUCHER_MAX_LONG["VEV_5200"]
        buy_capacity = max_long - position
        deviation = current_mid - opening_mid

        if timestamp >= late_start and position > 0:
            qty = min(position, bid_size, late_clip)
            if qty > 0:
                orders.append(Order("VEV_5200", best_bid, -qty))
                position -= qty
                buy_capacity += qty

        if position > 0 and (current_mid >= opening_mid - flatten_band or best_bid >= fair + 2.0):
            qty = min(position, bid_size, max(step, late_clip))
            if qty > 0:
                orders.append(Order("VEV_5200", best_bid, -qty))
                position -= qty
                buy_capacity += qty

        if current_mid <= opening_mid - band and best_ask <= fair + 1.5 and buy_capacity > 0:
            aggressiveness = 1 + int(abs(deviation) // band)
            qty = min(step * aggressiveness, buy_capacity, ask_size)
            if qty > 0:
                orders.append(Order("VEV_5200", best_ask, qty))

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

    def _compute_voucher_fairs(
        self,
        order_depths: Dict[str, OrderDepth],
        velvet_fair: float | None,
    ) -> Dict[str, float]:
        if velvet_fair is None:
            return {}

        observed_extrinsic: Dict[int, float] = {}
        mids: Dict[int, float] = {}
        for strike in VOUCHER_STRIKES:
            product = f"VEV_{strike}"
            order_depth = order_depths.get(product)
            if order_depth is None:
                continue
            best_bid, _ = self._best_bid(order_depth)
            best_ask, _ = self._best_ask(order_depth)
            if best_bid is None or best_ask is None:
                continue
            mid = 0.5 * (best_bid + best_ask)
            mids[strike] = mid
            intrinsic = max(velvet_fair - strike, 0.0)
            observed_extrinsic[strike] = max(0.5 if strike >= 6000 else 0.0, mid - intrinsic)

        liquid = [k for k in [5000, 5100, 5200, 5300, 5400, 5500] if k in observed_extrinsic]
        scale = 1.0
        if liquid:
            ratios = [observed_extrinsic[k] / max(HIST_EXTRINSIC[k], 0.5) for k in liquid]
            ratios.sort()
            scale = max(0.7, min(1.4, ratios[len(ratios) // 2]))

        fairs: Dict[str, float] = {}
        for strike in VOUCHER_STRIKES:
            intrinsic = max(velvet_fair - strike, 0.0)
            prior = HIST_EXTRINSIC[strike] * scale
            candidates: List[float] = []

            if strike == 5000 and 5100 in mids:
                candidates.append(mids[5100] + WIDTH_PRIOR[(5000, 5100)])
            if strike == 5100:
                if 5000 in mids:
                    candidates.append(mids[5000] - WIDTH_PRIOR[(5000, 5100)])
                if 5200 in mids:
                    candidates.append(mids[5200] + WIDTH_PRIOR[(5100, 5200)])
            if strike == 5200:
                if 5100 in mids:
                    candidates.append(mids[5100] - WIDTH_PRIOR[(5100, 5200)])
                if 5300 in mids:
                    candidates.append(mids[5300] + WIDTH_PRIOR[(5200, 5300)])
            if strike == 5300:
                if 5200 in mids:
                    candidates.append(mids[5200] - WIDTH_PRIOR[(5200, 5300)])
                if 5400 in mids:
                    candidates.append(mids[5400] + WIDTH_PRIOR[(5300, 5400)])
            if strike == 5400:
                if 5300 in mids:
                    candidates.append(mids[5300] - WIDTH_PRIOR[(5300, 5400)])
                if 5500 in mids:
                    candidates.append(mids[5500] + WIDTH_PRIOR[(5400, 5500)])
            if strike == 5500:
                if 5400 in mids:
                    candidates.append(mids[5400] - WIDTH_PRIOR[(5400, 5500)])
                if 6000 in mids:
                    candidates.append(mids[6000] + WIDTH_PRIOR[(5500, 6000)])

            ladder_fair = sum(candidates) / len(candidates) if candidates else intrinsic + prior
            ladder_extrinsic = max(0.5 if strike >= 6000 else 0.0, ladder_fair - intrinsic)
            extrinsic = 0.70 * ladder_extrinsic + 0.30 * prior
            if strike >= 6000:
                extrinsic = min(extrinsic, 0.75)
            fair = intrinsic + max(0.5 if strike >= 6000 else 0.0, extrinsic)
            fairs[f"VEV_{strike}"] = fair

        previous = None
        for strike in sorted(VOUCHER_STRIKES):
            product = f"VEV_{strike}"
            fair = fairs[product]
            if previous is not None:
                fair = min(fair, previous)
                fairs[product] = fair
            previous = fair

        return fairs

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
        sigma = GENERIC_VOL[strike]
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