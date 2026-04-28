"""Shared configuration objects for toolkit defaults and per-product tuning."""

from __future__ import annotations

from dataclasses import dataclass, field


ROUND_ZERO_PRODUCT_DEFAULTS = {
    "EMERALDS": {"fair_value": 10000.0, "position_limit": 80, "feature_window": 50},
    "TOMATOES": {"fair_value": None, "position_limit": 80, "feature_window": 25},
}


@dataclass
class ProductConfig:
    product: str
    fair_value: float | None = None
    position_limit: int = 20
    passive_fill_fraction: float = 0.25
    feature_window: int = 25


@dataclass
class ToolkitConfig:
    data_dir: str = "Round 0/data"
    output_dir: str = "Round 0/graphs"
    product_configs: dict[str, ProductConfig] = field(default_factory=dict)

    def get_product(self, product: str) -> ProductConfig:
        return self.product_configs.get(product, default_product_config(product))


def default_product_config(product: str) -> ProductConfig:
    defaults = ROUND_ZERO_PRODUCT_DEFAULTS.get(product, {})
    return ProductConfig(product=product, **defaults)
