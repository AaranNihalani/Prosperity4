"""Submission-facing helpers for trader scaffolding and state serialization."""

from __future__ import annotations

import json
from pathlib import Path
from textwrap import dedent

try:
    import jsonpickle
except ModuleNotFoundError:  # pragma: no cover
    jsonpickle = None

from .types import OrderIntent


TRADER_DATA_LIMIT = 50_000


def serialize_trader_data(payload: object) -> str:
    if jsonpickle is not None:
        value = jsonpickle.encode(payload, make_refs=False)
    else:
        value = json.dumps(payload, separators=(",", ":"))
    if len(value) > TRADER_DATA_LIMIT:
        raise ValueError(f"Serialized traderData exceeds {TRADER_DATA_LIMIT} characters")
    return value


def deserialize_trader_data(payload: str) -> object:
    if not payload:
        return {}
    if jsonpickle is not None:
        return jsonpickle.decode(payload)
    return json.loads(payload)


def trader_data_size_warning(payload: object, threshold: int = 45_000) -> str | None:
    encoded = serialize_trader_data(payload)
    if len(encoded) >= threshold:
        return f"traderData is {len(encoded)} chars; close to Prosperity's 50,000-char limit"
    return None


def parse_debug_log(text: str) -> dict[str, object]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    buys = [line for line in lines if line.startswith("BUY")]
    sells = [line for line in lines if line.startswith("SELL")]
    timestamps = [line for line in lines if "timestamp" in line.lower()]
    return {
        "line_count": len(lines),
        "buy_lines": buys,
        "sell_lines": sells,
        "timestamp_lines": timestamps,
    }


def conversion_observation_from_payload(payload: dict[str, object]) -> dict[str, float]:
    return {
        "bidPrice": float(payload.get("bidPrice", 0.0)),
        "askPrice": float(payload.get("askPrice", 0.0)),
        "transportFees": float(payload.get("transportFees", 0.0)),
        "exportTariff": float(payload.get("exportTariff", 0.0)),
        "importTariff": float(payload.get("importTariff", 0.0)),
        "sunlight": float(payload.get("sunlight", payload.get("sunlightIndex", 0.0))),
        "humidity": float(payload.get("humidity", payload.get("sugarPrice", 0.0))),
    }


def generate_trader_source(class_name: str = "Trader", include_bid: bool = False) -> str:
    bid_method = ""
    if include_bid:
        bid_method = "\n    def bid(self):\n        return 15\n"
    return (
        "from datamodel import Order, OrderDepth, TradingState\n"
        "from typing import List\n\n\n"
        f"class {class_name}:\n"
        f"{bid_method}"
        "    def run(self, state: TradingState):\n"
        "        result = {}\n"
        "        for product, order_depth in state.order_depths.items():\n"
        "            orders: List[Order] = []\n"
        "            if order_depth.sell_orders:\n"
        "                best_ask = min(order_depth.sell_orders)\n"
        "                ask_volume = -order_depth.sell_orders[best_ask]\n"
        "                orders.append(Order(product, best_ask, min(ask_volume, 1)))\n"
        "            result[product] = orders\n"
        "        conversions = 0\n"
        "        traderData = \"\"\n"
        "        return result, conversions, traderData\n"
    )


def scaffold_trader(path: str | Path, *, include_bid: bool = False) -> Path:
    destination = Path(path)
    destination.write_text(generate_trader_source(include_bid=include_bid), encoding="utf-8")
    return destination


def order_intents_to_dict(orders: list[OrderIntent]) -> dict[str, list[dict[str, int]]]:
    grouped: dict[str, list[dict[str, int]]] = {}
    for order in orders:
        grouped.setdefault(order.product, []).append({"price": order.price, "quantity": order.quantity})
    return grouped
