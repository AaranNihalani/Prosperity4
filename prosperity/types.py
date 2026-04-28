"""Typed research objects shared across loading, replay, and export layers."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class BookLevel:
    price: int
    volume: int


@dataclass
class BookSnapshot:
    round_id: int
    day: int
    timestamp: int
    product: str
    bid_levels: tuple[BookLevel, ...]
    ask_levels: tuple[BookLevel, ...]
    mid_price: float
    profit_and_loss: float | None = None
    derived_metrics: dict[str, float] = field(default_factory=dict)


@dataclass
class TradePrint:
    round_id: int
    day: int
    timestamp: int
    product: str
    price: float
    quantity: int
    buyer: str | None = None
    seller: str | None = None
    currency: str | None = None


@dataclass
class OrderIntent:
    product: str
    price: int
    quantity: int

    @property
    def side(self) -> str:
        return "BUY" if self.quantity > 0 else "SELL"


@dataclass
class FillEvent:
    product: str
    timestamp: int
    price: int
    quantity: int
    liquidity: str


@dataclass
class RejectedOrder:
    product: str
    timestamp: int
    reason: str
    orders: tuple[OrderIntent, ...]


@dataclass
class ReplayState:
    timestamp: int
    positions: dict[str, int] = field(default_factory=dict)
    cash: float = 0.0
    marked_pnl: float = 0.0
    fills: list[FillEvent] = field(default_factory=list)
    rejected_orders: list[RejectedOrder] = field(default_factory=list)
    diagnostics: dict[str, float] = field(default_factory=dict)
