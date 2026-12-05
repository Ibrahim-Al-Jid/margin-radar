"""Shared fixtures.

The small CSVs in tests/fixtures are real rows copied out of the Olist dataset
(three whole orders), so the tests exercise the same values the analysis sees.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from margin_radar.load import build_line_items

FIXTURES = Path(__file__).parent / "fixtures"
REAL_DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="session")
def tables() -> dict[str, pd.DataFrame]:
    return {
        "order_items": pd.read_csv(FIXTURES / "order_items.csv"),
        "products": pd.read_csv(FIXTURES / "products.csv"),
        "orders": pd.read_csv(FIXTURES / "orders.csv"),
        "categories": pd.read_csv(FIXTURES / "categories.csv", encoding="utf-8-sig"),
    }


@pytest.fixture(scope="session")
def catalog(tables):
    return build_line_items(tables)


@pytest.fixture(scope="session")
def full_catalog(tables):
    return build_line_items(tables, drop_statuses=())
