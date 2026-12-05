import pytest

from margin_radar import losses, metrics


def test_loss_lines_finds_freight_above_price(catalog):
    losing = losses.loss_lines(catalog.line_items)
    assert len(losing) == 1
    row = losing.iloc[0]
    assert row["price_cents"] == 1495
    assert row["freight_cents"] == 1823
    assert row["net_cents"] == -328


def test_loss_lines_are_worst_first(catalog):
    losing = losses.loss_lines(catalog.line_items)
    assert list(losing["net_cents"]) == sorted(losing["net_cents"])


def test_thin_lines_keep_money_but_give_half_to_freight(catalog):
    thin = losses.thin_lines(catalog.line_items)
    assert (thin["net_cents"] >= 0).all()
    assert (thin["freight_share_pct"] >= 50).all()
    # the fixture's 21.33 / 15.10 line keeps 29% of its price: thin
    assert len(thin) == 3


def test_breakeven_is_the_unit_freight():
    assert losses.breakeven_price_cents(1823) == 1823.0


def test_target_price_clears_the_margin():
    freight = 1568.113208
    for margin in (0.0, 0.2, 0.35):
        price = losses.target_price_cents(freight, margin)
        assert price - freight >= margin * price - 1e-6


def test_target_price_rejects_impossible_margins():
    with pytest.raises(ValueError):
        losses.target_price_cents(100, 1.0)
    with pytest.raises(ValueError):
        losses.target_price_cents(100, -0.1)


@pytest.mark.parametrize("cents,expected", [
    (1568.11, 1590), (90, 90), (91, 190), (190, 190), (100, 190),
    (374.95, 390), (0.5, 90),
])
def test_round_up_to_price_point(cents, expected):
    assert losses.round_up_to_price_point(cents) == expected


def test_round_up_to_price_point_rejects_bad_input():
    with pytest.raises(ValueError):
        losses.round_up_to_price_point(0)
    with pytest.raises(ValueError):
        losses.round_up_to_price_point(100, ending_cents=120)


def test_price_guidance_on_the_fixture(catalog):
    table = losses.add_price_guidance(metrics.product_table(catalog.line_items))
    row = table.loc["4e3f399366b0047a572b6682f9bb166e"]
    assert row["status"] == "losing"
    assert row["breakeven_price_cents"] == 1823
    assert row["target_price_cents"] == pytest.approx(2278.75)
    assert row["suggested_price_cents"] == 2290
    assert row["breakeven_gap_cents"] == pytest.approx(1823 - 1495)
    assert row["suggested_gap_cents"] == pytest.approx(2290 - 1495)


def test_status_thresholds():
    base = {"net_cents": 10, "freight_share_pct": 10.0}
    assert losses.status_for({**base, "net_cents": -1}) == "losing"
    assert losses.status_for({**base, "freight_share_pct": 50.0}) == "thin"
    assert losses.status_for({**base, "freight_share_pct": 30.0}) == "watch"
    assert losses.status_for(base) == "healthy"


def test_suggested_price_never_loses_on_its_own_unit():
    for freight in (1, 850, 1823, 29916.7):
        suggested = losses.round_up_to_price_point(losses.target_price_cents(freight, 0.2))
        assert suggested > freight
