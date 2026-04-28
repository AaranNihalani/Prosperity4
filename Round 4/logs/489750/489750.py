"""Round 4 starting point copied from the strongest stable Round 3 baseline."""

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
ROUND_TTE_DAYS = 7
VELVET_DELTA_CAP = 170.0
VOUCHER_VOL = {
    4000: 0.180,
    4500: 0.180,
    5000: 0.182,
    5100: 0.183,
    5200: 0.184,
    5300: 0.185,
    5400: 0.180,
    5500: 0.185,
    6000: 0.190,
    6500: 0.190,
}
VOUCHER_STRIKES = [4000, 4500, 5000, 5100, 5200, 5300, 5400, 5500, 6000, 6500]
VOUCHER_MAX_LONG = {
    "VEV_4000": 20,
    "VEV_4500": 30,
    "VEV_5000": 60,
    "VEV_5100": 50,
    "VEV_5200": 50,
    "VEV_5300": 40,
    "VEV_5400": 20,
    "VEV_5500": 10,
    "VEV_6000": 0,
    "VEV_6500": 0,
}
VOUCHER_MAX_SHORT = {
    "VEV_4000": 40,
    "VEV_4500": 50,
    "VEV_5000": 80,
    "VEV_5100": 100,
    "VEV_5200": 100,
    "VEV_5300": 80,
    "VEV_5400": 50,
    "VEV_5500": 40,
    "VEV_6000": 0,
    "VEV_6500": 0,
}
DISABLED_PRODUCTS = {"VEV_6000", "VEV_6500"}
COUNTERPARTY_SCALE = {
    "HYDROGEL_PACK": 120.0,
    "VELVETFRUIT_EXTRACT": 120.0,
}
COUNTERPARTY_WEIGHTS = {
    "HYDROGEL_PACK": {
        "Mark 14": {"buy": 0.9, "sell": -0.9},
        "Mark 38": {"buy": -0.9, "sell": 0.9},
        "Mark 22": {"buy": -0.1, "sell": 0.1},
    },
    "VELVETFRUIT_EXTRACT": {
        "Mark 01": {"buy": 1.1, "sell": -0.8},
        "Mark 14": {"buy": 0.9, "sell": -0.7},
        "Mark 22": {"buy": -0.5, "sell": 0.4},
        "Mark 49": {"buy": -1.1, "sell": 0.9},
        "Mark 55": {"buy": -1.3, "sell": 1.0},
        "Mark 67": {"buy": 0.8, "sell": -0.5},
    },
}

HIGH_RISK_VOUCHERS = {"VEV_5000", "VEV_5100", "VEV_5200", "VEV_5300", "VEV_5400", "VEV_5500"}


class Trader:
    def run(self, state: TradingState):
        memory = self._load_state(state.traderData)
        day_index, remaining_days = self._update_day_state(memory, state.timestamp)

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
                fair += self._counterparty_bias(product, state.market_trades.get(product, []))
            elif product == "VELVETFRUIT_EXTRACT":
                fair, metrics = self._update_velvet_state(memory, mid, micro)
                fair += self._counterparty_bias(product, state.market_trades.get(product, []))
            else:
                continue
            fairs[product] = fair
            product_metrics[product] = metrics

        voucher_fairs = self._compute_voucher_fairs(
            state.order_depths,
            fairs.get("VELVETFRUIT_EXTRACT"),
            remaining_days,
        )
        valuations = dict(fairs)
        valuations.update(voucher_fairs)
        self._update_pnl_memory(memory, state, valuations)

        option_delta = self._option_portfolio_delta(
            state.position,
            fairs.get("VELVETFRUIT_EXTRACT"),
            remaining_days,
        )
        velvet_open = float(memory.get("open_VELVETFRUIT_EXTRACT", fairs.get("VELVETFRUIT_EXTRACT", 0.0)))
        velvet_mid = fairs.get("VELVETFRUIT_EXTRACT", velvet_open)
        velvet_delta = velvet_mid - velvet_open
        regime_bullish = velvet_delta > 0.0
        regime_strong_bull = velvet_delta > 4.0

        result: Dict[str, List[Order]] = {product: [] for product in state.order_depths}

        hydrogel_depth = state.order_depths.get("HYDROGEL_PACK")
        if hydrogel_depth is not None and "HYDROGEL_PACK" in fairs:
            result["HYDROGEL_PACK"] = self._trade_hydrogel(
                hydrogel_depth,
                state.position.get("HYDROGEL_PACK", 0),
                fairs["HYDROGEL_PACK"],
                product_metrics["HYDROGEL_PACK"],
                state.timestamp,
                float(memory.get("open_HYDROGEL_PACK", fairs["HYDROGEL_PACK"])),
                self._pnl_scale(memory, "HYDROGEL_PACK", 500.0, 0.75, 0.50),
            )

        projected_option_delta = option_delta
        voucher_products = sorted(
            [
                product
                for product in state.order_depths
                if product.startswith("VEV_")
                and product in voucher_fairs
                and product not in DISABLED_PRODUCTS
            ],
            key=lambda product: int(product.split("_")[1]),
        )
        velvet_spot = fairs.get("VELVETFRUIT_EXTRACT")
        if velvet_spot is not None:
            for product in voucher_products:
                orders, delta_change = self._trade_voucher(
                    state.order_depths[product],
                    product,
                    state.position.get(product, 0),
                    voucher_fairs[product],
                    velvet_spot,
                    remaining_days,
                    projected_option_delta,
                    self._pnl_scale(memory, product, 20.0, 0.75, 0.50),
                )
                result[product] = orders
                projected_option_delta += delta_change

        velvet_depth = state.order_depths.get("VELVETFRUIT_EXTRACT")
        if velvet_depth is not None and "VELVETFRUIT_EXTRACT" in fairs:
            result["VELVETFRUIT_EXTRACT"] = self._trade_velvet(
                velvet_depth,
                state.position.get("VELVETFRUIT_EXTRACT", 0),
                fairs["VELVETFRUIT_EXTRACT"],
                product_metrics["VELVETFRUIT_EXTRACT"],
                projected_option_delta,
                velvet_open,
                regime_bullish,
                regime_strong_bull,
                self._pnl_scale(memory, "VELVETFRUIT_EXTRACT", 500.0, 0.75, 0.50),
            )

        return result, 0, self._dump_state(memory)

    def _trade_hydrogel(
        self,
        order_depth: OrderDepth,
        position: int,
        fair: float,
        metrics: Dict[str, float],
        timestamp: int,
        opening_mid: float,
        risk_scale: float,
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS["HYDROGEL_PACK"]
        buy_capacity = limit - position
        sell_capacity = limit + position
        risk_scale = max(0.25, min(1.0, risk_scale))

        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        spread = best_ask - best_bid
        imbalance = metrics["imbalance"]
        micro_gap = metrics["micro_gap"]
        ret1 = metrics["ret1"]
        zscore = metrics["zscore"]
        current_mid = 0.5 * (best_bid + best_ask)
        early_bear = current_mid < opening_mid - 10.0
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
        if early_bear:
            buy_edge += 0.2
            sell_edge -= 0.4
        if timestamp >= 70000:
            buy_edge += 0.6
            sell_edge += 0.6
        if risk_scale < 1.0:
            buy_edge += 0.8 * (1.0 - risk_scale)
            sell_edge += 0.8 * (1.0 - risk_scale)

        if risk_scale < 0.5:
            flatten_size = 12 if timestamp < 85000 else 18
            if position > 0:
                q = min(position, sell_capacity, order_depth.buy_orders[best_bid], flatten_size)
                if q > 0:
                    orders.append(Order("HYDROGEL_PACK", best_bid, -q))
                    sell_capacity -= q
                    position -= q
            elif position < 0:
                q = min((-position), buy_capacity, -order_depth.sell_orders[best_ask], flatten_size)
                if q > 0:
                    orders.append(Order("HYDROGEL_PACK", best_ask, q))
                    buy_capacity -= q
                    position += q

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge and position < late_comfort and not early_bear:
                quantity = min(ask_volume, buy_capacity, int(max(1.0, 20.0 * risk_scale)))
                if quantity > 0:
                    orders.append(Order("HYDROGEL_PACK", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge and position > -late_comfort:
                quantity = min(bid_volume, sell_capacity, int(max(1.0, 20.0 * risk_scale)))
                if quantity > 0:
                    orders.append(Order("HYDROGEL_PACK", bid_price, -quantity))
                    sell_capacity -= quantity

        if timestamp >= 70000:
            if position > late_comfort:
                q = min(position - late_comfort, sell_capacity, order_depth.buy_orders[best_bid], 16 if timestamp < 85000 else 24)
                if q > 0:
                    orders.append(Order("HYDROGEL_PACK", best_bid, -q))
                    sell_capacity -= q
            elif position < -late_comfort:
                q = min((-position) - late_comfort, buy_capacity, -order_depth.sell_orders[best_ask], 16 if timestamp < 85000 else 24)
                if q > 0:
                    orders.append(Order("HYDROGEL_PACK", best_ask, q))
                    buy_capacity -= q

        reservation = fair - 0.12 * position + 3.2 * micro_gap - 1.1 * imbalance - 0.12 * ret1
        if early_bear:
            reservation -= 5.0
        buy_quote = min(int(math.floor(reservation - 2)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + 2)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = (20 if spread >= 16 else 14)
            sell_size = (20 if spread >= 16 else 14)
            size_scale = 0.55 + 0.45 * risk_scale
            buy_size = int(round(buy_size * size_scale))
            sell_size = int(round(sell_size * size_scale))
            if zscore <= -1.2:
                buy_size += 6
                sell_size = max(0, sell_size - 4)
            elif zscore >= 1.2:
                sell_size += 6
                buy_size = max(0, buy_size - 4)
            if position > max(80, late_comfort):
                buy_size = max(0, buy_size - 8)
                sell_size += 6
            elif position < -max(80, late_comfort):
                sell_size = max(0, sell_size - 8)
                buy_size += 6
            if early_bear:
                buy_size = max(0, buy_size - 6)
                sell_size += 8
            if risk_scale < 0.5:
                buy_size = max(0, buy_size - 6)
                sell_size = max(0, sell_size - 2)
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
        regime_bullish: bool,
        regime_strong_bull: bool,
        risk_scale: float,
    ) -> List[Order]:
        orders: List[Order] = []
        limit = POSITION_LIMITS["VELVETFRUIT_EXTRACT"]
        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        current_mid = 0.5 * (best_bid + best_ask)
        target_position = int(round(-option_delta))
        risk_scale = max(0.25, min(1.0, risk_scale))
        if regime_bullish:
            dip = opening_mid - current_mid
            if dip >= 15:
                target_position += 10
            if dip >= 35:
                target_position += 10
        if regime_strong_bull:
            target_position += 5
        target_position = max(-limit, min(limit, target_position))
        buy_capacity = limit - position
        sell_capacity = limit + position

        spread = best_ask - best_bid
        imbalance = metrics["imbalance"]
        micro_gap = metrics["micro_gap"]
        ret1 = metrics["ret1"]
        zscore = metrics["zscore"]
        buy_edge = 2.5
        sell_edge = 2.5
        if zscore <= -1.5:
            buy_edge -= 0.4
        elif zscore >= 1.5:
            sell_edge -= 0.4
        if risk_scale < 1.0:
            buy_edge += 0.6 * (1.0 - risk_scale)
            sell_edge += 0.6 * (1.0 - risk_scale)

        hedge_gap = target_position - position
        hedge_threshold = 20 if risk_scale >= 0.75 else 12 if risk_scale >= 0.5 else 8
        hedge_limit = 24 if spread >= 5 else 16
        hedge_limit = max(8, int(round(hedge_limit * (0.5 + 0.5 * risk_scale))))
        if hedge_gap > hedge_threshold:
            q = min(hedge_gap - hedge_threshold, buy_capacity, -order_depth.sell_orders[best_ask], hedge_limit)
            if q > 0:
                orders.append(Order("VELVETFRUIT_EXTRACT", best_ask, q))
                buy_capacity -= q
        elif hedge_gap < -hedge_threshold:
            q = min(-hedge_gap - hedge_threshold, sell_capacity, order_depth.buy_orders[best_bid], hedge_limit)
            if q > 0:
                orders.append(Order("VELVETFRUIT_EXTRACT", best_bid, -q))
                sell_capacity -= q

        if risk_scale < 0.5:
            flatten_size = 14
            if position > target_position:
                q = min(position - target_position, sell_capacity, order_depth.buy_orders[best_bid], flatten_size)
                if q > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", best_bid, -q))
                    sell_capacity -= q
            elif position < target_position:
                q = min(target_position - position, buy_capacity, -order_depth.sell_orders[best_ask], flatten_size)
                if q > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", best_ask, q))
                    buy_capacity -= q

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge and position < target_position + 20:
                quantity = min(ask_volume, buy_capacity, int(max(1.0, 18.0 * risk_scale)))
                if quantity > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", ask_price, quantity))
                    buy_capacity -= quantity

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge and position > target_position - 20:
                quantity = min(bid_volume, sell_capacity, int(max(1.0, 18.0 * risk_scale)))
                if quantity > 0:
                    orders.append(Order("VELVETFRUIT_EXTRACT", bid_price, -quantity))
                    sell_capacity -= quantity

        reservation = fair - 0.025 * (position - target_position) + 1.0 * micro_gap - 0.4 * imbalance - 0.05 * ret1
        buy_quote = min(int(math.floor(reservation - 1)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + 1)), best_ask - 1)

        if buy_quote < sell_quote:
            buy_size = 10 if spread >= 5 else 6
            sell_size = 8 if spread >= 5 else 4
            size_scale = 0.55 + 0.45 * risk_scale
            buy_size = int(round(buy_size * size_scale))
            sell_size = int(round(sell_size * size_scale))
            if regime_bullish:
                sell_size = max(0, sell_size - 4)
            if target_position - position > 20:
                buy_size += 6
                sell_size = max(0, sell_size - 4)
            elif position - target_position > 20:
                sell_size += 6
                buy_size = max(0, buy_size - 4)
            if risk_scale < 0.5:
                buy_size = max(0, buy_size - 4)
                sell_size = max(0, sell_size - 2)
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
        spot: float,
        remaining_days: int,
        gross_delta: float,
        risk_scale: float,
    ) -> tuple[List[Order], float]:
        orders: List[Order] = []
        delta_change = 0.0
        risk_scale = max(0.25, min(1.0, risk_scale))
        max_long = max(0, int(round(VOUCHER_MAX_LONG[product] * (0.5 + 0.5 * risk_scale))))
        max_short = max(0, int(round(VOUCHER_MAX_SHORT[product] * (0.5 + 0.5 * risk_scale))))
        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders, delta_change
        spread = best_ask - best_bid
        strike = int(product.split("_")[1])
        tte_years = max(0, remaining_days) / 252.0
        delta_per_unit = max(self._voucher_delta(spot, strike, tte_years), 1e-6)
        buy_capacity = max(0, min(max_long - position, int(max(0.0, (VELVET_DELTA_CAP - gross_delta) / delta_per_unit))))
        sell_capacity = max(0, min(max_short + position, int(max(0.0, (VELVET_DELTA_CAP + gross_delta) / delta_per_unit))))
        if buy_capacity <= 0 and sell_capacity <= 0:
            return orders, delta_change

        profile = self._voucher_profile(strike, spread)
        if profile is None:
            return orders, delta_change
        buy_edge, sell_edge, quote_size, inventory_skew = profile
        if risk_scale < 1.0:
            buy_edge += 0.6 * (1.0 - risk_scale)
            sell_edge += 0.6 * (1.0 - risk_scale)
            quote_size = max(2, int(round(quote_size * (0.55 + 0.45 * risk_scale))))

        high_risk = product in HIGH_RISK_VOUCHERS
        de_risk = high_risk and risk_scale < 0.65
        if de_risk:
            if position > 0:
                unwind = min(
                    position,
                    sell_capacity,
                    order_depth.buy_orders[best_bid],
                    max(4, int(round(position * (0.65 if risk_scale < 0.5 else 0.40)))),
                )
                if unwind > 0:
                    orders.append(Order(product, best_bid, -unwind))
                    sell_capacity -= unwind
                    delta_change -= unwind * delta_per_unit
                    position -= unwind
            elif position < 0:
                cover = min(
                    -position,
                    buy_capacity,
                    -order_depth.sell_orders[best_ask],
                    max(4, int(round((-position) * (0.65 if risk_scale < 0.5 else 0.40)))),
                )
                if cover > 0:
                    orders.append(Order(product, best_ask, cover))
                    buy_capacity -= cover
                    delta_change += cover * delta_per_unit
                    position += cover
            if position > 0:
                buy_capacity = 0
                sell_edge = max(0.5, sell_edge - 0.6)
            elif position < 0:
                sell_capacity = 0
                buy_edge = max(0.5, buy_edge - 0.6)

        for ask_price in sorted(order_depth.sell_orders):
            ask_volume = -order_depth.sell_orders[ask_price]
            if ask_price <= fair - buy_edge:
                current_delta = gross_delta + delta_change
                delta_room = max(0.0, VELVET_DELTA_CAP - current_delta)
                quantity = min(ask_volume, buy_capacity, int(delta_room / delta_per_unit))
                if quantity > 0:
                    orders.append(Order(product, ask_price, quantity))
                    buy_capacity -= quantity
                    delta_change += quantity * delta_per_unit

        for bid_price in sorted(order_depth.buy_orders, reverse=True):
            bid_volume = order_depth.buy_orders[bid_price]
            if bid_price >= fair + sell_edge:
                current_delta = gross_delta + delta_change
                delta_room = max(0.0, VELVET_DELTA_CAP + current_delta)
                quantity = min(bid_volume, sell_capacity, int(delta_room / delta_per_unit))
                if quantity > 0:
                    orders.append(Order(product, bid_price, -quantity))
                    sell_capacity -= quantity
                    delta_change -= quantity * delta_per_unit

        reservation = fair - inventory_skew * position
        quote_gap = 1 if spread >= 2 else 0
        if spread >= 6:
            quote_gap += 1
        buy_quote = min(int(math.floor(reservation - quote_gap)), best_bid + 1)
        sell_quote = max(int(math.ceil(reservation + quote_gap)), best_ask - 1)
        if buy_quote < sell_quote:
            current_delta = gross_delta + delta_change
            if buy_capacity > 0 and quote_size > 0:
                quote_buy_cap = int(max(0.0, (VELVET_DELTA_CAP - current_delta) / delta_per_unit))
                q = min(quote_size, buy_capacity, quote_buy_cap)
                if q > 0:
                    orders.append(Order(product, buy_quote, q))
                    delta_change += q * delta_per_unit
                    current_delta += q * delta_per_unit
            if sell_capacity > 0 and quote_size > 0 and max_short > 0:
                quote_sell_cap = int(max(0.0, (VELVET_DELTA_CAP + current_delta) / delta_per_unit))
                q = min(max(4, quote_size // 2), sell_capacity, quote_sell_cap)
                if q > 0:
                    orders.append(Order(product, sell_quote, -q))
                    delta_change -= q * delta_per_unit
        return orders, delta_change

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
        remaining_days: int,
    ) -> Dict[str, float]:
        if velvet_fair is None:
            return {}

        tte_years = max(0, remaining_days) / 252.0
        fairs: Dict[str, float] = {}
        for strike in VOUCHER_STRIKES:
            fair = self._bs_call(velvet_fair, strike, tte_years, VOUCHER_VOL[strike])
            fairs[f"VEV_{strike}"] = fair

        return fairs

    def _update_pnl_memory(self, memory: Dict[str, float], state: TradingState, valuations: Dict[str, float]):
        for product, fair in valuations.items():
            cash_key = f"cash_{product}"
            cash = float(memory.get(cash_key, 0.0))
            for trade in state.own_trades.get(product, []):
                qty = float(trade.quantity)
                buyer = getattr(trade, "buyer", None)
                seller = getattr(trade, "seller", None)
                if buyer == "SUBMISSION":
                    cash -= float(trade.price) * qty
                elif seller == "SUBMISSION":
                    cash += float(trade.price) * qty
            memory[cash_key] = cash
            position = float(state.position.get(product, 0))
            pnl = cash + position * float(fair)
            memory[f"pnl_{product}"] = pnl
            peak_key = f"peak_{product}"
            peak = float(memory.get(peak_key, pnl))
            if pnl > peak:
                memory[peak_key] = pnl

    def _pnl_scale(
        self,
        memory: Dict[str, float],
        product: str,
        peak_floor: float,
        soft_ratio: float,
        hard_ratio: float,
    ) -> float:
        pnl = float(memory.get(f"pnl_{product}", 0.0))
        peak = float(memory.get(f"peak_{product}", pnl))
        if peak <= peak_floor or peak <= 0.0:
            return 1.0
        drawdown = peak - pnl
        soft_drawdown = peak * (1.0 - soft_ratio)
        hard_drawdown = peak * (1.0 - hard_ratio)
        if drawdown <= soft_drawdown:
            return 1.0
        if drawdown >= hard_drawdown:
            return 0.25
        if hard_drawdown <= soft_drawdown:
            return 0.25
        alpha = (drawdown - soft_drawdown) / (hard_drawdown - soft_drawdown)
        return max(0.25, 1.0 - 0.75 * alpha)

    def _norm_cdf(self, x: float) -> float:
        return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

    def _option_portfolio_delta(self, positions: Dict[str, int], spot: float | None, remaining_days: int) -> float:
        if spot is None:
            return 0.0
        tte_years = max(0, remaining_days) / 252.0
        total = 0.0
        for product, pos in positions.items():
            if not product.startswith("VEV_"):
                continue
            strike = int(product.split("_")[1])
            total += pos * self._voucher_delta(spot, strike, tte_years)
        return total

    def _voucher_delta(self, spot: float, strike: int, tte_years: float) -> float:
        if tte_years <= 0.0:
            return 1.0 if spot > strike else 0.0
        sigma = VOUCHER_VOL[strike]
        if sigma <= 1e-9:
            return 1.0 if spot > strike else 0.0
        d1 = (math.log(spot / strike) + 0.5 * sigma * sigma * tte_years) / (sigma * math.sqrt(tte_years))
        return self._norm_cdf(d1)

    def _bs_call(self, spot: float, strike: int, tte_years: float, sigma: float) -> float:
        if spot <= 0.0 or strike <= 0 or sigma <= 0.0:
            return max(spot - strike, 0.0)
        intrinsic = max(spot - strike, 0.0)
        if tte_years <= 0.0:
            return intrinsic
        sqrt_t = math.sqrt(tte_years)
        denom = sigma * sqrt_t
        if denom <= 1e-12:
            return intrinsic
        d1 = (math.log(spot / strike) + 0.5 * sigma * sigma * tte_years) / denom
        d2 = d1 - denom
        return spot * self._norm_cdf(d1) - strike * self._norm_cdf(d2)

    def _voucher_profile(self, strike: int, spread: float):
        if strike <= 4500:
            buy_edge = 7.5 if spread <= 10 else 8.5
            sell_edge = 10.0 if spread <= 10 else 11.5
            quote_size = 6
            inventory_skew = 0.030
        elif strike == 5000:
            buy_edge = 3.8 if spread <= 6 else 4.5
            sell_edge = 5.8 if spread <= 6 else 6.5
            quote_size = 12
            inventory_skew = 0.030
        elif strike == 5100:
            buy_edge = 3.0 if spread <= 5 else 3.8
            sell_edge = 4.8 if spread <= 5 else 5.6
            quote_size = 14
            inventory_skew = 0.030
        elif strike == 5200:
            buy_edge = 2.2 if spread <= 4 else 3.0
            sell_edge = 3.8 if spread <= 4 else 4.6
            quote_size = 16
            inventory_skew = 0.025
        elif strike == 5300:
            buy_edge = 1.5 if spread <= 3 else 2.1
            sell_edge = 2.8 if spread <= 3 else 3.4
            quote_size = 14
            inventory_skew = 0.022
        elif strike == 5400:
            buy_edge = 1.0 if spread <= 2 else 1.4
            sell_edge = 2.0 if spread <= 2 else 2.5
            quote_size = 10
            inventory_skew = 0.020
        elif strike == 5500:
            buy_edge = 0.8 if spread <= 2 else 1.1
            sell_edge = 1.4 if spread <= 2 else 1.8
            quote_size = 8
            inventory_skew = 0.018
        else:
            return None

        if spread >= 8:
            buy_edge += 0.6
            sell_edge += 0.6
            quote_size = max(4, quote_size - 2)
        return buy_edge, sell_edge, quote_size, inventory_skew

    def _update_day_state(self, memory: Dict[str, float], timestamp: int):
        previous_timestamp = int(memory.get("prev_timestamp", timestamp))
        day_index = int(memory.get("day_index", 0))
        if "prev_timestamp" in memory and timestamp < previous_timestamp:
            day_index += 1
        memory["prev_timestamp"] = timestamp
        memory["day_index"] = day_index
        remaining_days = max(0, ROUND_TTE_DAYS - day_index)
        return day_index, remaining_days

    def _counterparty_bias(self, product: str, trades: List) -> float:
        weights = COUNTERPARTY_WEIGHTS.get(product)
        if not weights or not trades:
            return 0.0
        total = 0.0
        for trade in trades:
            qty = float(getattr(trade, "quantity", 0))
            buyer = getattr(trade, "buyer", None)
            seller = getattr(trade, "seller", None)
            if buyer in weights:
                total += weights[buyer].get("buy", 0.0) * qty
            if seller in weights:
                total += weights[seller].get("sell", 0.0) * qty
        scale = COUNTERPARTY_SCALE.get(product, 160.0)
        return max(-3.0, min(3.0, total / scale))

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