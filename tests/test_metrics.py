from margin_radar import metrics


def test_totals_add_up(catalog):
    frame = catalog.line_items
    totals = metrics.totals(frame)
    assert totals["line_items"] == len(frame)
    assert totals["revenue_cents"] == int(frame["price_cents"].sum())
    assert totals["freight_cents"] == int(frame["freight_cents"].sum())
    assert totals["net_cents"] == totals["revenue_cents"] - totals["freight_cents"]
    assert totals["orders"] == frame["order_id"].nunique()


def test_product_table_aggregates_one_row_per_product(catalog):
    table = metrics.product_table(catalog.line_items)
    assert len(table) == catalog.line_items["product_id"].nunique()
    assert table["units"].sum() == len(catalog.line_items)
    assert table["revenue_cents"].sum() == catalog.line_items["price_cents"].sum()
    assert table["net_cents"].sum() == catalog.line_items["net_cents"].sum()


def test_product_net_margin_and_averages(catalog):
    table = metrics.product_table(catalog.line_items)
    row = table.loc["4e3f399366b0047a572b6682f9bb166e"]  # the 14.95 / 18.23 line
    assert row["units"] == 1
    assert row["avg_price_cents"] == 1495
    assert row["avg_freight_cents"] == 1823
    assert row["net_cents"] == -328
    assert round(row["net_margin_pct"], 2) == round(-328 / 1495 * 100, 2)
    assert row["category"] == "books_technical"


def test_category_table_sums_to_the_catalog(catalog):
    table = metrics.category_table(catalog.line_items)
    assert table["revenue_cents"].sum() == catalog.line_items["price_cents"].sum()
    assert table["units"].sum() == len(catalog.line_items)
    assert table["products"].sum() >= catalog.line_items["product_id"].nunique()


def test_loss_counts_on_products_and_categories(catalog):
    products = metrics.product_table(catalog.line_items)
    losing = products.loc[products["net_cents"] < 0]
    assert list(losing.index) == ["4e3f399366b0047a572b6682f9bb166e"]
    assert losing["loss_lines"].iloc[0] == 1


def test_monthly_table_groups_every_line(catalog):
    table = metrics.monthly_table(catalog.line_items)
    assert table["units"].sum() == len(catalog.line_items)
    assert list(table.index) == sorted(table.index)
