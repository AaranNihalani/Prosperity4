from typing import Dict, List
import json
import importlib.util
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


CONFIG = {
    "HYDROGEL_PACK": {
        "anchor_mode": "fixed",
        "anchor": 10000.0,
        "band": 18.0,
        "flatten_band": 6.0,
        "step": 18,
        "max_long": 200,
        "max_short": 200,
        "late_start": 70000,
        "late_clip": 40,
    },
    "VELVETFRUIT_EXTRACT": {
        "anchor_mode": "open",
        "band": 12.0,
        "flatten_band": 4.0,
        "step": 10,
        "max_long": 80,
        "max_short": 80,
        "late_start": 70000,
        "late_clip": 20,
    },
    "VEV_4000": {
        "anchor_mode": "open",
        "band": 32.0,
        "flatten_band": 10.0,
        "step": 20,
        "max_long": 120,
        "max_short": 80,
        "late_start": 70000,
        "late_clip": 30,
    },
    "VEV_4500": {
        "anchor_mode": "open",
        "band": 28.0,
        "flatten_band": 10.0,
        "step": 20,
        "max_long": 120,
        "max_short": 80,
        "late_start": 70000,
        "late_clip": 30,
    },
    "VEV_5000": {
        "anchor_mode": "open",
        "band": 10.0,
        "flatten_band": 4.0,
        "step": 24,
        "max_long": 180,
        "max_short": 100,
        "late_start": 70000,
        "late_clip": 40,
    },
    "VEV_5100": {
        "anchor_mode": "open",
        "band": 10.0,
        "flatten_band": 4.0,
        "step": 24,
        "max_long": 180,
        "max_short": 100,
        "late_start": 70000,
        "late_clip": 40,
    },
    "VEV_5200": {
        "anchor_mode": "open",
        "band": 12.0,
        "flatten_band": 4.0,
        "step": 18,
        "max_long": 120,
        "max_short": 60,
        "late_start": 70000,
        "late_clip": 35,
    },
    "VEV_5300": {
        "anchor_mode": "open",
        "band": 6.0,
        "flatten_band": 2.0,
        "step": 14,
        "max_long": 80,
        "max_short": 40,
        "late_start": 70000,
        "late_clip": 25,
    },
    "VEV_5400": {
        "anchor_mode": "open",
        "band": 3.0,
        "flatten_band": 1.0,
        "step": 8,
        "max_long": 40,
        "max_short": 0,
        "late_start": 65000,
        "late_clip": 15,
    },
    "VEV_5500": {
        "anchor_mode": "open",
        "band": 2.0,
        "flatten_band": 1.0,
        "step": 6,
        "max_long": 20,
        "max_short": 0,
        "late_start": 65000,
        "late_clip": 10,
    },
    "VEV_6000": {
        "anchor_mode": "disabled",
    },
    "VEV_6500": {
        "anchor_mode": "disabled",
    },
}


class Trader:
    def run(self, state: TradingState):
        memory = self._load_state(state.traderData)
        result: Dict[str, List[Order]] = {}

        mids: Dict[str, float] = {}
        best_quotes: Dict[str, tuple[int, int, int, int]] = {}

        for product, depth in state.order_depths.items():
            best_bid, bid_size = self._best_bid(depth)
            best_ask, ask_size = self._best_ask(depth)
            if best_bid is None or best_ask is None:
                result[product] = []
                continue
            mid = 0.5 * (best_bid + best_ask)
            mids[product] = mid
            best_quotes[product] = (best_bid, bid_size, best_ask, ask_size)
            memory.setdefault(f"open_{product}", mid)

        for product, depth in state.order_depths.items():
            config = CONFIG.get(product, {"anchor_mode": "disabled"})
            if config["anchor_mode"] == "disabled" or product not in best_quotes:
                result[product] = []
                continue
            position = state.position.get(product, 0)
            orders = self._trade_product(
                product=product,
                order_depth=depth,
                position=position,
                mid=mids[product],
                config=config,
                timestamp=state.timestamp,
                memory=memory,
            )
            result[product] = orders

        return result, 0, self._dump_state(memory)

    def _trade_product(
        self,
        *,
        product: str,
        order_depth: OrderDepth,
        position: int,
        mid: float,
        config: Dict[str, float | int | str],
        timestamp: int,
        memory: Dict[str, float],
    ) -> List[Order]:
        orders: List[Order] = []
        best_bid, bid_size = self._best_bid(order_depth)
        best_ask, ask_size = self._best_ask(order_depth)
        if best_bid is None or best_ask is None:
            return orders

        anchor_mode = str(config["anchor_mode"])
        anchor = float(config["anchor"]) if anchor_mode == "fixed" else float(memory[f"open_{product}"])
        band = float(config["band"])
        flatten_band = float(config["flatten_band"])
        step = int(config["step"])
        max_long = int(config["max_long"])
        max_short = int(config["max_short"])
        late_start = int(config["late_start"])
        late_clip = int(config["late_clip"])

        buy_capacity = max_long - position
        sell_capacity = max_short + position
        deviation = mid - anchor
        spread = best_ask - best_bid

        # Late-session inventory reduction first. On the hidden path this was the key miss.
        if timestamp >= late_start:
            if position > 0:
                qty = min(position, sell_capacity, bid_size, late_clip)
                if qty > 0:
                    orders.append(Order(product, best_bid, -qty))
                    position -= qty
                    sell_capacity -= qty
            elif position < 0:
                qty = min(-position, buy_capacity, ask_size, late_clip)
                if qty > 0:
                    orders.append(Order(product, best_ask, qty))
                    position += qty
                    buy_capacity -= qty

        # Realize mean reversion instead of holding through it.
        if abs(deviation) <= flatten_band:
            if position > 0:
                qty = min(position, sell_capacity, bid_size, max(step, late_clip))
                if qty > 0:
                    orders.append(Order(product, best_bid, -qty))
                    position -= qty
                    sell_capacity -= qty
            elif position < 0:
                qty = min(-position, buy_capacity, ask_size, max(step, late_clip))
                if qty > 0:
                    orders.append(Order(product, best_ask, qty))
                    position += qty
                    buy_capacity -= qty

        # Only trade when price is clearly away from the anchor.
        if deviation <= -band and buy_capacity > 0:
            aggressiveness = 1 + int(abs(deviation) // band)
            qty = min(step * aggressiveness, buy_capacity, ask_size)
            if qty > 0:
                orders.append(Order(product, best_ask, qty))
        elif deviation >= band and sell_capacity > 0:
            aggressiveness = 1 + int(abs(deviation) // band)
            qty = min(step * aggressiveness, sell_capacity, bid_size)
            if qty > 0:
                orders.append(Order(product, best_bid, -qty))

        # No passive quoting. It has been the main source of churn.
        return orders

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