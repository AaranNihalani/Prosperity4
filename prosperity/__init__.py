"""Prosperity research toolkit.

The package is organized around three layers:

- normalized data loading and feature generation
- replay/backtesting and strategy evaluation
- dashboard/CLI/export tooling for local research and submission prep
"""

from .config import ProductConfig, ToolkitConfig, default_product_config

__all__ = ["ProductConfig", "ToolkitConfig", "default_product_config"]
