"""Loss detectors and the price a row needs to stop losing.

Two different "losing rows" exist and they are reported separately:

* a line item that loses money - its freight is larger than its price;
* a product (or category) that loses money in total - across all its units,
  the freight recorded is larger than the revenue.

The price guidance is exact arithmetic on recorded freight, not a guess at a
cost: a unit with freight F needs a price above F to be net positive, and
F / (1 - margin) to clear a target net margin.
"""
from __future__ import annotations

import math

import pandas as pd

DEFAULT_TARGET_MARGIN = 0.20
THIN_FREIGHT_SHARE_PCT = 50.0
WATCH_FREIGHT_SHARE_PCT = 30.0


def loss_lines(line_items: pd.DataFrame) -> pd.DataFrame:
    """Line items where price - freight is negative, worst first."""
    return line_items.loc[line_items["net_cents"] < 0].sort_values(
        ["net_cents", "order_id", "order_item_id"]
    )


def thin_lines(line_items: pd.DataFrame,
               max_freight_share_pct: float = THIN_FREIGHT_SHARE_PCT) -> pd.DataFrame:
    """Line items that still make money but give at least half of the price to freight."""
    share = line_items["freight_cents"] / line_items["price_cents"].replace(0, pd.NA) * 100
    mask = (line_items["net_cents"] >= 0) & (share >= max_freight_share_pct)
    return line_items.loc[mask].assign(freight_share_pct=share[mask]).sort_values(
        "freight_share_pct", ascending=False
    )


def loss_products(products: pd.DataFrame) -> pd.DataFrame:
    return products.loc[products["net_cents"] < 0]


def loss_categories(categories: pd.DataFrame) -> pd.DataFrame:
    return categories.loc[categories["net_cents"] < 0]


def breakeven_price_cents(unit_freight_cents: float) -> float:
    """Price at which one unit nets exactly zero."""
    return float(unit_freight_cents)


def target_price_cents(unit_freight_cents: float, target_margin: float = DEFAULT_TARGET_MARGIN) -> float:
    """Price at which one unit clears ``target_margin`` of its own price after freight."""
    if not 0 <= target_margin < 1:
        raise ValueError("target_margin must be in [0, 1)")
    return float(unit_freight_cents) / (1 - target_margin)


def round_up_to_price_point(cents: float, ending_cents: int = 90) -> int:
    """Smallest price at or above ``cents`` that ends in ``ending_cents`` (default .90).

    Retail-looking prices are what a shop can actually set; the breakeven itself
    is kept in its own column so the exact number is never lost.
    """
    if cents <= 0:
        raise ValueError("price must be positive")
    if not 0 <= ending_cents < 100:
        raise ValueError("ending_cents must be in [0, 100)")
    ceiling = math.ceil(cents)
    candidate = ceiling - (ceiling % 100) + ending_cents
    while candidate < ceiling:
        candidate += 100
    return int(candidate)


def status_for(row: pd.Series) -> str:
    if row["net_cents"] < 0:
        return "losing"
    share = row["freight_share_pct"]
    if share is None or pd.isna(share):
        return "unknown"
    if share >= THIN_FREIGHT_SHARE_PCT:
        return "thin"
    if share >= WATCH_FREIGHT_SHARE_PCT:
        return "watch"
    return "healthy"


def add_price_guidance(table: pd.DataFrame,
                       target_margin: float = DEFAULT_TARGET_MARGIN) -> pd.DataFrame:
    """Add breakeven price, a target-margin price, a retail price point and a status."""
    out = table.copy()
    out["breakeven_price_cents"] = out["unit_freight_cents"].map(breakeven_price_cents)
    out["target_price_cents"] = out["unit_freight_cents"].map(
        lambda freight: target_price_cents(freight, target_margin)
    )
    out["suggested_price_cents"] = out["target_price_cents"].map(round_up_to_price_point)
    out["breakeven_gap_cents"] = out["breakeven_price_cents"] - out["avg_price_cents"]
    out["suggested_gap_cents"] = out["suggested_price_cents"] - out["avg_price_cents"]
    out["status"] = out.apply(status_for, axis=1)
    out.attrs["target_margin"] = target_margin
    return out
