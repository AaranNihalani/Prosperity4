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
REVERSION_CONFIG = {
    "HYDROGEL_PACK": {
        "anchor_mode": "fixed",
        "anchor": HYDROGEL_ANCHOR,
        "band": 20.0,
        "exit_band": 8.0,
        "target_unit": 70,
        "trade_step": 35,
        "quote_size": 20,
        "max_long": 200,
        "max_short": 200,
        "inventory_skew": 0.05,
    },
    "VELVETFRUIT_EXTRACT": {
        "anchor_mode": "open",
        "band": 10.0,
        "exit_band": 4.0,
        "target_unit": 60,
        "trade_step": 25,
        "quote_size": 14,
        "max_long": 200,
        "max_short": 200,
        "inventory_skew": 0.035,
    },
    "VEV_4000": {
        "anchor_mode": "open",
        "band": 30.0,
        "exit_band": 10.0,
        "target_unit": 80,
        "trade_step": 20,
        "quote_size": 10,
        "max_long": 180,
        "max_short": 140,
        "inventory_skew": 0.02,
    },
    "VEV_4500": {
        "anchor_mode": "open",
        "band": 30.0,
        "exit_band": 10.0,
        "target_unit": 80,
        "trade_step": 20,
        "quote_size": 10,
        "max_long": 180,
        "max_short": 140,
        "inventory_skew": 0.02,
    },
    "VEV_5000": {
        "anchor_mode": "open",
        "band": 10.0,
        "exit_band": 4.0,
        "target_unit": 90,
        "trade_step": 30,
        "quote_size": 15,
        "max_long": 300,
        "max_short": 220,
        "inventory_skew": 0.015,
    },
    "VEV_5100": {
        "anchor_mode": "open",
        "band": 10.0,
        "exit_band": 4.0,
        "target_unit": 90,
        "trade_step": 30,
        "quote_size": 15,
        "max_long": 300,
        "max_short": 220,
        "inventory_skew": 0.015,
    },
    "VEV_5200": {
        "anchor_mode": "open",
        "band": 10.0,
        "exit_band": 4.0,
        "target_unit": 80,
        "trade_step": 25,
        "quote_size": 12,
        "max_long": 240,
        "max_short": 220,
        "inventory_skew": 0.018,
    },
    "VEV_5300": {
        "anchor_mode": "open",
        "band": 5.0,
        "exit_band": 2.0,
        "target_unit": 60,
        "trade_step": 20,
        "quote_size": 10,
        "max_long": 220,
        "max_short": 180,
        "inventory_skew": 0.02,
    },
    "VEV_5400": {
        "anchor_mode": "open",
        "band": 3.0,
        "exit_band": 1.0,
        "target_unit": 30,
        "trade_step": 10,
        "quote_size": 6,
        "max_long": 100,
        "max_short": 80,
        "inventory_skew": 0.025,
    },
    "VEV_5500": {
        "anchor_mode": "open",
        "band": 2.0,
        "exit_band": 1.0,
        "target_unit": 20,
        "trade_step": 8,
        "quote_size": 5,
        "max_long": 70,
        "max_short": 40,
        "inventory_skew": 0.03,
    },
}
VOUCHER_PRODUCTS = [
    "VEV_4000",
    "VEV_4500",
    "VEV_5000",
    "VEV_5100",
    "VEV_5200",
    "VEV_5300",
    "VEV_5400",
    "VEV_5500",
]


class Trader:
    def run(self, state: TradingState):
        memory = self._load_state(state.traderData)
        result: Dict[str, List[Order]] = {}

        mids: Dict[str, float] = {}
        micro_gaps: Dict[str, float] = {}
        best_quotes: Dict[str, tuple[int, int]] = {}

        for product, order_depth in state.order_depths.items():
            best_bid, best_bid_volume = self._best_bid(order_depth)
            best_ask, best_ask_volume = self._best_ask(order_depth)
            if best_bid is None or best_ask is None:
                result[product] = []
                continue
            mid = 0.5 * (best_bid + best_ask)
            mids[product] = mid
            best_quotes[product] = (best_bid, best_ask)
            memory.setdefault(f"open_{product}", mid)
            micro = self._microprice(best_bid, best_bid_volume, best_ask, best_ask_volume)
            micro_gaps[product] = micro - mid

        for product, order_depth in state.order_depths.items():
            position = state.position.get(product, 0)
            if product == "HYDROGEL_PACK":
                anchor = HYDROGEL_ANCHOR
                residual = 0.0
                orders = self._trade_anchor_reversion(order_depth, product, position, mids.get(product), anchor, residual, micro_gaps.get(product, 0.0))
            elif product == "VELVETFRUIT_EXTRACT":
                anchor = float(memory.get("open_VELVETFRUIT_EXTRACT", mids.get(product, 0.0)))
                residual = 0.0
                orders = self._trade_anchor_reversion(order_depth, product, position, mids.get(product), anchor, residual, micro_gaps.get(product, 0.0))
            elif product in VOUCHER_PRODUCTS:
                anchor = float(memory.get(f"open_{product}", mids.get(product, 0.0)))
                residual = self._voucher_residual(product, mids)
                orders = self._trade_anchor_reversion(order_depth, product, position, mids.get(product), anchor, residual, micro_gaps.get(product, 0.0))
            else:
                orders = []
            result[product] = orders

        return result, 0, self._dump_state(memory)

    def _trade_anchor_reversion(
        self,
        order_depth: OrderDepth,
        product: str,
        position: int,
        mid: float | None,
        anchor: float,
        residual: float,
        micro_gap: float,
    ) -> List[Order]:
        orders: List[Order] = []
        best_bid, _ = self._best_bid(order_depth)
        best_ask, _ = self._best_ask(order_depth)
        if best_bid is None or best_ask is None or mid is None:
            return orders

        cfg = REVERSION_CONFIG[product]
        band = cfg["band"]
        exit_band = cfg["exit_band"]
        target_unit = cfg["target_unit"]
        trade_step = cfg["trade_step"]
        quote_size = cfg["quote_size"]
        max_long = cfg["max_long"]
        max_short = cfg["max_short"]
        inv_skew = cfg["inventory_skew"]

        buy_capacity = max_long - position
        sell_capacity = max_short + position
        spread = best_ask - best_bid

        effective_anchor = anchor
        if product == "VEV_5200":
            effective_anchor -= 1.5 * residual
        elif product == "VEV_5300":
            effective_anchor -= 0.75 * residual
        elif product in {"VEV_5000", "VEV_5100"}:
            effective_anchor -= 0.35 * residual

        deviation = mid - effective_anchor
        target_position = 0
        if abs(deviation) >= band:
            tiers = min(4, int(abs(deviation) // band))
            target_position = int(math.copysign(tiers * target_unit, -deviation))
        target_position = max(-max_short, min(max_long, target_position))

        # Flatten aggressively when price returns near the anchor.
        if abs(deviation) <= exit_band:
            if position > 0:
                qty = min(position, max(trade_step, quote_size * 2), sell_capacity, order_depth.buy_orders[best_bid])
                if qty > 0:
                    orders.append(Order(product, best_bid, -qty))
                    sell_capacity -= qty
                    position -= qty
            elif position < 0:
                qty = min(-position, max(trade_step, quote_size * 2), buy_capacity, -order_depth.sell_orders[best_ask])
                if qty > 0:
                    orders.append(Order(product, best_ask, qty))
                    buy_capacity -= qty
                    position += qty

        # Move toward target inventory once the band is breached.
        if target_position > position and buy_capacity > 0:
            qty = min(target_position - position, trade_step, buy_capacity, -order_depth.sell_orders[best_ask])
            if qty > 0:
                orders.append(Order(product, best_ask, qty))
                buy_capacity -= qty
        elif target_position < position and sell_capacity > 0:
            qty = min(position - target_position, trade_step, sell_capacity, order_depth.buy_orders[best_bid])
            if qty > 0:
                orders.append(Order(product, best_bid, -qty))
                sell_capacity -= qty

        # Passive recycling around the anchor, with mild microstructure tilt.
        reservation = effective_anchor - inv_skew * position + 0.25 * micro_gap
        bid_target = int(math.floor(reservation - exit_band))
        ask_target = int(math.ceil(reservation + exit_band))
        buy_quote = min(best_bid + 1, bid_target)
        sell_quote = max(best_ask - 1, ask_target)

        if buy_quote < sell_quote:
            buy_size = quote_size
            sell_size = quote_size
            if deviation <= -band:
                buy_size += quote_size
                sell_size = max(0, sell_size - quote_size // 2)
            elif deviation >= band:
                sell_size += quote_size
                buy_size = max(0, buy_size - quote_size // 2)
            if product == "VEV_5200" and residual > 1.5:
                buy_size = max(0, buy_size - quote_size)
                sell_size += quote_size // 2
            if product in {"VEV_5400", "VEV_5500"}:
                sell_size = min(sell_size, quote_size)
            if buy_size > 0 and buy_capacity > 0 and position < max_long:
                qty = min(buy_size, buy_capacity)
                if qty > 0:
                    orders.append(Order(product, buy_quote, qty))
            if sell_size > 0 and sell_capacity > 0 and position > -max_short:
                qty = min(sell_size, sell_capacity)
                if qty > 0:
                    orders.append(Order(product, sell_quote, -qty))
        return orders

    def _voucher_residual(self, product: str, mids: Dict[str, float]) -> float:
        if product == "VEV_5200" and "VEV_5100" in mids and "VEV_5300" in mids and "VEV_5200" in mids:
            fair = 0.5 * (mids["VEV_5100"] + mids["VEV_5300"])
            return mids["VEV_5200"] - fair
        if product == "VEV_5300" and "VEV_5200" in mids and "VEV_5400" in mids and "VEV_5300" in mids:
            fair = 0.5 * (mids["VEV_5200"] + mids["VEV_5400"])
            return mids["VEV_5300"] - fair
        if product == "VEV_5000" and "VEV_5100" in mids and "VEV_5000" in mids:
            fair = mids["VEV_5100"] + 88.0
            return mids["VEV_5000"] - fair
        if product == "VEV_5100" and "VEV_5000" in mids and "VEV_5200" in mids and "VEV_5100" in mids:
            fair = 0.5 * ((mids["VEV_5000"] - 88.0) + (mids["VEV_5200"] + 72.0))
            return mids["VEV_5100"] - fair
        return 0.0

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