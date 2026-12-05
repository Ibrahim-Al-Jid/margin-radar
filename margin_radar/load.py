"""Load the Olist tables and join them into one line-item frame.

Sources (public, no key, no spend): the CSVs published in
https://github.com/olist/work-at-olist-data/tree/master/datasets, pinned by
SHA-256 in ``data/source.json`` so a run can prove it read the same bytes.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .money import to_cents

ORDER_ITEMS_FILE = "olist_order_items_dataset.csv"
PRODUCTS_FILE = "olist_products_dataset.csv"
ORDERS_FILE = "olist_orders_dataset.csv"
CATEGORIES_FILE = "product_category_name_translation.csv"

# Canceled orders and unavailable stock never became a sale: their line items
# carry a price and a freight but no revenue, so they are dropped by default.
EXCLUDED_STATUSES = ("canceled", "unavailable")

UNKNOWN_CATEGORY = "unknown"

# Two product categories in the products table have no row in the translation
# file. They keep their Portuguese name, readable, rather than being merged
# into "unknown".
_EXTRA_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "kitchen_portables_and_food_preparers",
}


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_source_manifest(data_dir: Path) -> dict:
    manifest = Path(data_dir) / "source.json"
    if not manifest.exists():
        return {}
    return json.loads(manifest.read_text())


def verify_sources(data_dir: Path) -> list[dict]:
    """Compare the files on disk with the pinned hashes. Returns one row per file."""
    data_dir = Path(data_dir)
    manifest = read_source_manifest(data_dir)
    checks = []
    for entry in manifest.get("files", []):
        path = data_dir / entry["name"]
        actual = file_sha256(path) if path.exists() else None
        checks.append({
            "name": entry["name"],
            "expected": entry["sha256"],
            "actual": actual,
            "ok": actual == entry["sha256"],
        })
    return checks


def load_tables(data_dir: Path) -> dict[str, pd.DataFrame]:
    """Read the four tables the analysis needs."""
    data_dir = Path(data_dir)
    missing = [
        name for name in (ORDER_ITEMS_FILE, PRODUCTS_FILE, ORDERS_FILE, CATEGORIES_FILE)
        if not (data_dir / name).exists()
    ]
    if missing:
        raise FileNotFoundError(
            f"missing {', '.join(missing)} in {data_dir} - run `margin-radar fetch-data` first"
        )
    return {
        "order_items": pd.read_csv(data_dir / ORDER_ITEMS_FILE),
        "products": pd.read_csv(data_dir / PRODUCTS_FILE),
        "orders": pd.read_csv(data_dir / ORDERS_FILE),
        "categories": pd.read_csv(data_dir / CATEGORIES_FILE, encoding="utf-8-sig"),
    }


def category_lookup(categories: pd.DataFrame) -> dict[str, str]:
    lookup = dict(zip(categories["product_category_name"], categories["product_category_name_english"]))
    lookup.update(_EXTRA_TRANSLATIONS)
    return lookup


def normalise_category(name, lookup: dict[str, str]) -> str:
    if name is None or (isinstance(name, float) and pd.isna(name)) or str(name).strip() == "":
        return UNKNOWN_CATEGORY
    key = str(name).strip()
    return lookup.get(key, key.replace("_", " "))


@dataclass
class Catalog:
    """Line items with the recorded money, plus what was left out and why."""

    line_items: pd.DataFrame
    excluded: dict[str, int] = field(default_factory=dict)
    source: dict = field(default_factory=dict)

    @property
    def units(self) -> int:
        return len(self.line_items)

    @property
    def orders(self) -> int:
        return int(self.line_items["order_id"].nunique())


def build_line_items(tables: dict[str, pd.DataFrame],
                     drop_statuses=EXCLUDED_STATUSES,
                     manifest: dict | None = None) -> Catalog:
    """Join items, products, orders and categories into one frame.

    Money columns are integer cents:
      ``price_cents``   what the customer paid for the item
      ``freight_cents`` the freight recorded on that line
      ``net_cents``     price minus freight - the honest "net" of this dataset
    """
    items = tables["order_items"].copy()
    items["price_cents"] = items["price"].map(to_cents)
    items["freight_cents"] = items["freight_value"].map(to_cents)
    items["net_cents"] = items["price_cents"] - items["freight_cents"]

    lookup = category_lookup(tables["categories"])
    products = tables["products"][["product_id", "product_category_name", "product_weight_g"]].copy()
    products["category"] = products["product_category_name"].map(lambda name: normalise_category(name, lookup))
    products = products[["product_id", "category", "product_weight_g"]]

    orders = tables["orders"][["order_id", "order_status", "order_purchase_timestamp"]].copy()
    orders["purchase_month"] = (
        pd.to_datetime(orders["order_purchase_timestamp"]).dt.to_period("M").astype(str)
    )
    orders = orders[["order_id", "order_status", "purchase_month"]]

    frame = (
        items.merge(products, on="product_id", how="left")
        .merge(orders, on="order_id", how="left")
    )
    # An item whose product or order row is missing cannot be categorised or
    # status-checked; it stays, labelled, and the report counts it.
    frame["category"] = frame["category"].fillna(UNKNOWN_CATEGORY)
    frame["order_status"] = frame["order_status"].fillna("unknown")

    excluded: dict[str, int] = {}
    if drop_statuses:
        mask = frame["order_status"].isin(drop_statuses)
        excluded = frame.loc[mask, "order_status"].value_counts().sort_index().to_dict()
        excluded = {str(k): int(v) for k, v in excluded.items()}
        frame = frame.loc[~mask].copy()

    frame = frame.sort_values(["order_id", "order_item_id"]).reset_index(drop=True)
    if manifest is None:
        manifest = read_source_manifest(Path("data"))
    return Catalog(line_items=frame, excluded=excluded, source=manifest)
