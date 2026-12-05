"""Money helpers.

Every amount is handled as integer cents so that sums of tens of thousands of
line items do not drift, and so that a "row that loses money" is decided by an
exact comparison rather than a float epsilon.
"""
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")


def to_cents(value) -> int:
    """Convert a money value from the CSV (str, float or Decimal) to integer cents."""
    if value is None:
        raise ValueError("money value is None")
    amount = Decimal(str(value).strip())
    if amount.is_nan():
        raise ValueError("money value is NaN")
    return int(amount.quantize(CENT, rounding=ROUND_HALF_UP) * 100)


def from_cents(cents: float) -> float:
    """Render integer (or fractional) cents as a rounded float of reais."""
    return round(float(cents) / 100.0, 2)


def format_brl(cents: float) -> str:
    """Format cents as a Brazilian-real string, e.g. -R$ 1,234.56."""
    rounded = int(round(float(cents)))
    sign = "-" if rounded < 0 else ""
    whole, part = divmod(abs(rounded), 100)
    return f"{sign}R$ {whole:,}.{part:02d}"


def format_pct(value: float, digits: int = 1) -> str:
    return f"{value:.{digits}f}%"
