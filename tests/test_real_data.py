"""Checks against the full dataset. Skipped when data/ has not been fetched."""
import pandas as pd
import pytest

from margin_radar import losses, metrics
from margin_radar.audit import payment_reconciliation
from margin_radar.load import (ORDER_ITEMS_FILE, ORDERS_FILE, build_line_items,
                               load_tables, verify_sources)
from tests.conftest import REAL_DATA

pytestmark = pytest.mark.skipif(
    not (REAL_DATA / ORDER_ITEMS_FILE).exists() or not (REAL_DATA / ORDERS_FILE).exists(),
    reason="full Olist data not present; run `margin-radar fetch-data`",
)


@pytest.fixture(scope="module")
def real(tables_unused=None):
    tables = load_tables(REAL_DATA)
    payments = REAL_DATA / "olist_order_payments_dataset.csv"
    if payments.exists():
        tables["order_payments"] = pd.read_csv(payments)
    return tables, build_line_items(tables)


def test_pinned_hashes_match_the_files():
    checks = verify_sources(REAL_DATA)
    assert checks and all(c["ok"] for c in checks)


def test_totals_match_the_raw_csv(real):
    tables, catalog = real
    raw = tables["order_items"].merge(
        tables["orders"][["order_id", "order_status"]], on="order_id", how="left"
    )
    kept = raw.loc[~raw["order_status"].isin(("canceled", "unavailable"))]
    totals = metrics.totals(catalog.line_items)
    assert totals["line_items"] == len(kept) == len(raw) - sum(catalog.excluded.values())
    assert totals["revenue_cents"] == round(kept["price"].sum() * 100)
    assert totals["freight_cents"] == round(kept["freight_value"].sum() * 100)


def test_loss_lines_match_a_direct_count(real):
    tables, catalog = real
    raw = tables["order_items"].merge(
        tables["orders"][["order_id", "order_status"]], on="order_id", how="left"
    )
    raw = raw.loc[~raw["order_status"].isin(("canceled", "unavailable"))]
    expected = int((raw["freight_value"] > raw["price"]).sum())
    assert metrics.totals(catalog.line_items)["loss_lines"] == expected


def test_payments_reconcile_to_price_plus_freight(real):
    tables, _ = real
    audit = payment_reconciliation(tables)
    assert audit["available"] is True
    assert audit["matched_to_the_cent_pct"] > 99
    # payments cover item price plus freight, within a rounding margin
    expected = audit["item_price_cents"] + audit["freight_cents"]
    assert abs(audit["paid_cents"] - expected) / expected < 0.01


def test_every_losing_product_has_a_price_above_its_freight(real):
    _, catalog = real
    products = losses.add_price_guidance(metrics.product_table(catalog.line_items))
    losing = products.loc[products["net_cents"] < 0]
    assert (losing["suggested_price_cents"] > losing["breakeven_price_cents"]).all()
    assert (losing["breakeven_price_cents"] > 0).all()
