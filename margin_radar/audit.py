"""Cross-checks on the recorded money.

The payments table is the only independent record of what customers actually
paid. Reconciling it against the item lines shows what the ``freight_value``
field is, which matters for how the net number should be read.
"""
from __future__ import annotations

import pandas as pd

from .money import to_cents


def payment_reconciliation(tables: dict[str, pd.DataFrame]) -> dict:
    items = tables["order_items"]
    payments = tables["order_payments"] if "order_payments" in tables else None
    if payments is None:
        return {"available": False}

    per_order = (
        items.assign(
            price_cents=items["price"].map(to_cents),
            freight_cents=items["freight_value"].map(to_cents),
        )
        .groupby("order_id")[["price_cents", "freight_cents"]]
        .sum()
    )
    per_order["items_total_cents"] = per_order["price_cents"] + per_order["freight_cents"]

    paid = (
        payments.assign(paid_cents=payments["payment_value"].map(to_cents))
        .groupby("order_id")["paid_cents"]
        .sum()
    )
    matched = per_order.join(paid, how="inner")
    matched["diff_cents"] = matched["paid_cents"] - matched["items_total_cents"]
    exact = (matched["diff_cents"].abs() <= 1)

    return {
        "available": True,
        "orders_with_items": int(len(per_order)),
        "orders_with_payments": int(len(paid)),
        "matched_orders": int(len(matched)),
        "item_price_cents": int(per_order["price_cents"].sum()),
        "freight_cents": int(per_order["freight_cents"].sum()),
        "paid_cents": int(matched["paid_cents"].sum()),
        "matched_to_the_cent_pct": round(float(exact.mean()) * 100, 2),
        "median_abs_diff_cents": float(matched["diff_cents"].abs().median()),
        "max_abs_diff_cents": int(matched["diff_cents"].abs().max()),
    }
