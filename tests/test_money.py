import pytest

from margin_radar.money import format_brl, format_pct, from_cents, to_cents


@pytest.mark.parametrize("value,cents", [
    ("58.90", 5890), (13.29, 1329), ("0.85", 85), ("0.00", 0),
    ("-1.05", -105), (120, 12000), ("6735.00", 673500),
])
def test_to_cents_is_exact(value, cents):
    assert to_cents(value) == cents


@pytest.mark.parametrize("value", [None, "nan", float("nan")])
def test_to_cents_rejects_missing_money(value):
    with pytest.raises(ValueError):
        to_cents(value)


def test_from_cents_rounds_to_reais():
    assert from_cents(5890) == 58.9
    assert from_cents(1329) == 13.29


def test_format_brl():
    assert format_brl(5890) == "R$ 58.90"
    assert format_brl(1349440074) == "R$ 13,494,400.74"
    assert format_brl(-2746030) == "-R$ 27,460.30"


def test_format_pct():
    assert format_pct(83.362) == "83.4%"
    assert format_pct(20.0, 0) == "20%"


def test_cents_arithmetic_does_not_drift():
    # 0.01 added ten thousand times is exactly 100.00 in cents.
    total = sum(to_cents("0.01") for _ in range(10_000))
    assert total == 10_000
    assert format_brl(total) == "R$ 100.00"
