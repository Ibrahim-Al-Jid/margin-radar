"""The maths: revenue, freight and net, per line, per product, per category.

Definition used everywhere, and the only one this dataset supports:

    net = price - freight

``price`` is what the customer paid for the item. ``freight_value`` is the
freight recorded on that same line. There is no purchase cost in the dataset,
so "net" is not profit and the code never calls it profit.
"""
from __future__ import annotations

import pandas as pd

from .money import from_cents


def _pct(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    return (numerator / denominator.replace(0, pd.NA) * 100).astype("float64")


def _aggregate(frame: pd.DataFrame, by: str) -> pd.DataFrame:
    grouped = frame.groupby(by, observed=True)
    out = pd.DataFrame({
        "units": grouped.size(),
        "orders": grouped["order_id"].nunique(),
        "revenue_cents": grouped["price_cents"].sum(),
        "freight_cents": grouped["freight_cents"].sum(),
        "sellers": grouped["seller_id"].nunique(),
        "weight_g": grouped["product_weight_g"].mean(),
    })
    out["net_cents"] = out["revenue_cents"] - out["freight_cents"]
    out["net_margin_pct"] = _pct(out["net_cents"], out["revenue_cents"])
    out["freight_share_pct"] = _pct(out["freight_cents"], out["revenue_cents"])
    out["avg_price_cents"] = out["revenue_cents"] / out["units"]
    out["avg_freight_cents"] = out["freight_cents"] / out["units"]
    # Freight carried by one unit on average: the price at which that unit
    # stops losing money, before any rounding to a real price point.
    out["unit_freight_cents"] = out["avg_freight_cents"]
    return out


def _loss_counts(frame: pd.DataFrame, by: str) -> pd.DataFrame:
    losing = frame.loc[frame["net_cents"] < 0]
    counts = losing.groupby(by, observed=True).size().rename("loss_lines")
    return counts.to_frame()


def product_table(line_items: pd.DataFrame) -> pd.DataFrame:
    """One row per product: units, revenue, freight, net, and the loss count."""
    table = _aggregate(line_items, "product_id")
    table = table.join(_loss_counts(line_items, "product_id"))
    table["loss_lines"] = table["loss_lines"].fillna(0).astype(int)
    meta = (
        line_items.groupby("product_id", observed=True)
        .agg(category=("category", "first"), weight_g=("product_weight_g", "first"))
    )
    table = table.drop(columns=["weight_g"]).join(meta)
    return table.sort_values("net_cents").rename_axis("product_id")


def category_table(line_items: pd.DataFrame) -> pd.DataFrame:
    """One row per category."""
    table = _aggregate(line_items, "category")
    table = table.join(_loss_counts(line_items, "category"))
    table["loss_lines"] = table["loss_lines"].fillna(0).astype(int)
    products = line_items.groupby("category", observed=True)["product_id"].nunique().rename("products")
    table = table.join(products)
    return table.sort_values("net_cents").rename_axis("category")


def totals(line_items: pd.DataFrame) -> dict:
    """The headline numbers for the whole catalog, in cents and shares."""
    revenue = int(line_items["price_cents"].sum())
    freight = int(line_items["freight_cents"].sum())
    net = revenue - freight
    losing = line_items.loc[line_items["net_cents"] < 0]
    return {
        "line_items": int(len(line_items)),
        "orders": int(line_items["order_id"].nunique()),
        "products": int(line_items["product_id"].nunique()),
        "categories": int(line_items["category"].nunique()),
        "sellers": int(line_items["seller_id"].nunique()),
        "revenue_cents": revenue,
        "freight_cents": freight,
        "net_cents": net,
        "net_margin_pct": round(net / revenue * 100, 2) if revenue else None,
        "freight_share_pct": round(freight / revenue * 100, 2) if revenue else None,
        "avg_price": from_cents(revenue / len(line_items)) if len(line_items) else 0.0,
        "avg_freight": from_cents(freight / len(line_items)) if len(line_items) else 0.0,
        "loss_lines": int(len(losing)),
        "loss_lines_pct": round(len(losing) / len(line_items) * 100, 2) if len(line_items) else None,
        "loss_lines_revenue_cents": int(losing["price_cents"].sum()),
        "loss_lines_freight_cents": int(losing["freight_cents"].sum()),
        "loss_lines_net_cents": int(losing["net_cents"].sum()),
    }


def monthly_table(line_items: pd.DataFrame) -> pd.DataFrame:
    """Net margin by purchase month, to show whether the pattern is stable."""
    table = _aggregate(line_items, "purchase_month")
    return table.sort_index().rename_axis("month")
