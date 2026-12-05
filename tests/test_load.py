import pandas as pd

from margin_radar.load import (UNKNOWN_CATEGORY, build_line_items, category_lookup,
                               normalise_category)


def test_net_is_price_minus_freight(catalog):
    frame = catalog.line_items
    assert ((frame["price_cents"] - frame["freight_cents"]) == frame["net_cents"]).all()


def test_canceled_orders_are_dropped_by_default(catalog):
    assert "canceled" not in set(catalog.line_items["order_status"])
    assert catalog.excluded == {"canceled": 1}
    assert len(catalog.line_items) == 4


def test_canceled_orders_can_be_kept(full_catalog):
    assert len(full_catalog.line_items) == 5
    assert full_catalog.excluded == {}


def test_line_items_carry_category_and_month(catalog):
    frame = catalog.line_items
    assert set(frame["category"]) == {"books_technical", "sports_leisure"}
    assert set(frame["purchase_month"]) == {"2017-10", "2018-03"}
    assert frame["category"].notna().all()
    assert frame["order_status"].notna().all()


def test_categories_are_translated(tables):
    lookup = category_lookup(tables["categories"])
    assert normalise_category("informatica_acessorios", lookup) == "computers_accessories"
    assert normalise_category("livros_tecnicos", lookup) == "books_technical"


def test_missing_category_becomes_unknown(tables):
    lookup = category_lookup(tables["categories"])
    assert normalise_category(None, lookup) == UNKNOWN_CATEGORY
    assert normalise_category(float("nan"), lookup) == UNKNOWN_CATEGORY
    assert normalise_category("  ", lookup) == UNKNOWN_CATEGORY


def test_untranslated_category_is_readable_not_unknown(tables):
    lookup = category_lookup(tables["categories"])
    assert normalise_category("pc_gamer", lookup) == "pc_gamer"
    assert normalise_category("some_new_category", lookup) == "some new category"


def test_money_survives_the_join(catalog):
    frame = catalog.line_items
    # 3 x 21.33 + 14.95; the canceled order's 25.00 / 8.34 is excluded
    assert frame["price_cents"].sum() == 2133 * 3 + 1495
    assert frame["freight_cents"].sum() == 1510 * 3 + 1823
