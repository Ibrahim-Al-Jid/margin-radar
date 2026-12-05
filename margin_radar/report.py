"""Build the written report and the CSV extracts from the real data."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pandas as pd

from . import losses, metrics
from .audit import payment_reconciliation
from .load import Catalog
from .money import format_brl, format_pct

REPORT_FILE = "margin-radar-report.md"
SUMMARY_FILE = "summary.json"
PRODUCTS_FILE = "products.csv"
CATEGORIES_FILE = "categories.csv"
LOSS_LINES_FILE = "loss-lines.csv"
GUIDANCE_FILE = "price-guidance.csv"


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))
    def line(cells):
        return "| " + " | ".join(c.ljust(widths[i]) for i, c in enumerate(cells)) + " |"
    out = [line(headers), "|" + "|".join("-" * (w + 2) for w in widths) + "|"]
    out += [line(r) for r in rows]
    return "\n".join(out)


PRODUCT_COLUMNS = [
    "category", "units", "orders", "sellers", "revenue_cents", "freight_cents", "net_cents",
    "net_margin_pct", "freight_share_pct", "avg_price_cents", "avg_freight_cents",
    "breakeven_price_cents", "target_price_cents", "suggested_price_cents",
    "breakeven_gap_cents", "suggested_gap_cents", "loss_lines", "weight_g", "status",
]
CATEGORY_COLUMNS = [
    "products", "units", "orders", "sellers", "revenue_cents", "freight_cents", "net_cents",
    "net_margin_pct", "freight_share_pct", "avg_price_cents", "avg_freight_cents",
    "breakeven_price_cents", "target_price_cents", "suggested_price_cents",
    "breakeven_gap_cents", "suggested_gap_cents", "loss_lines", "status",
]


def to_reais(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Rename the cent columns to plain money columns and turn them into reais."""
    out = frame[[c for c in columns if c in frame.columns]].copy()
    for column in [c for c in out.columns if c.endswith("_cents")]:
        out[column] = (out[column] / 100).round(2)
    return out.rename(columns={c: c[: -len("_cents")] for c in out.columns if c.endswith("_cents")})


def _csv_table(frame: pd.DataFrame, out_dir: Path, name: str,
               columns: list[str] | None = None) -> Path:
    path = out_dir / name
    export = to_reais(frame, columns) if columns else frame
    export.to_csv(path, index=True, float_format="%.2f")
    return path


def build_report(catalog: Catalog,
                 out_dir: Path,
                 tables: dict[str, pd.DataFrame] | None = None,
                 target_margin: float = losses.DEFAULT_TARGET_MARGIN,
                 top: int = 15,
                 min_units_for_categories: int = 50) -> dict:
    """Write the markdown report, the summary JSON and the CSV extracts."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    line_items = catalog.line_items
    totals = metrics.totals(line_items)
    products = losses.add_price_guidance(metrics.product_table(line_items), target_margin)
    categories = losses.add_price_guidance(metrics.category_table(line_items), target_margin)
    losing_lines = losses.loss_lines(line_items)
    thin = losses.thin_lines(line_items)
    monthly = metrics.monthly_table(line_items)
    audit = payment_reconciliation(tables) if tables else {"available": False}

    losing_products = products.loc[products["net_cents"] < 0].sort_values("net_cents")
    losing_categories = categories.loc[categories["net_cents"] < 0]
    big_categories = categories.loc[categories["units"] >= min_units_for_categories]
    worst_margin_categories = big_categories.sort_values("net_margin_pct").head(top)

    months = line_items["purchase_month"].dropna()
    period = f"{months.min()} to {months.max()}" if len(months) else "unknown"

    # Money that comes back if every losing product is priced at its breakeven.
    recoverable_cents = int(-losing_products["net_cents"].sum())

    summary = {
        "generated": date.today().isoformat(),
        "period": period,
        "target_margin_pct": round(target_margin * 100, 1),
        "excluded_line_items": catalog.excluded,
        **totals,
        "loss_products": int(len(losing_products)),
        "loss_products_revenue_cents": int(losing_products["revenue_cents"].sum()),
        "loss_products_net_cents": int(losing_products["net_cents"].sum()),
        "loss_categories": int(len(losing_categories)),
        "thin_lines": int(len(thin)),
        "recoverable_at_breakeven_cents": recoverable_cents,
        "payments": audit,
    }
    (out_dir / SUMMARY_FILE).write_text(json.dumps(summary, indent=2) + "\n")

    _csv_table(products, out_dir, PRODUCTS_FILE, PRODUCT_COLUMNS)
    _csv_table(categories, out_dir, CATEGORIES_FILE, CATEGORY_COLUMNS)
    losing_lines[[
        "order_id", "order_item_id", "product_id", "category", "seller_id",
        "price_cents", "freight_cents", "net_cents", "purchase_month", "order_status",
    ]].pipe(to_reais, [
        "order_id", "order_item_id", "product_id", "category", "seller_id",
        "price_cents", "freight_cents", "net_cents", "purchase_month", "order_status",
    ]).to_csv(out_dir / LOSS_LINES_FILE, index=False)
    guidance_cols = ["category", "units", "avg_price_cents", "avg_freight_cents", "net_cents",
                     "net_margin_pct", "freight_share_pct", "breakeven_price_cents",
                     "target_price_cents", "suggested_price_cents", "breakeven_gap_cents", "status"]
    flagged = products.loc[products["status"].isin(["losing", "thin", "watch"])].sort_values("net_cents")
    _csv_table(flagged, out_dir, GUIDANCE_FILE, guidance_cols)

    def money_row(label, value_cents):
        return [label, format_brl(value_cents)]

    headline_rows = [
        ["Line items analysed", f"{totals['line_items']:,}"],
        ["Orders", f"{totals['orders']:,}"],
        ["Products", f"{totals['products']:,}"],
        ["Categories", f"{totals['categories']:,}"],
        ["Revenue (sum of item price)", format_brl(totals["revenue_cents"])],
        ["Freight recorded on those lines", format_brl(totals["freight_cents"])],
        ["Net (price - freight)", format_brl(totals["net_cents"])],
        ["Net as a share of price", format_pct(totals["net_margin_pct"])],
        ["Average item price / freight", f"{format_brl(totals['avg_price'] * 100)} / {format_brl(totals['avg_freight'] * 100)}"],
    ]

    loss_rows = [
        ["Line items that lose money (freight above price)", f"{totals['loss_lines']:,} ({format_pct(totals['loss_lines_pct'])})"],
        ["Money those lines take in", format_brl(totals["loss_lines_revenue_cents"])],
        ["Freight on those lines", format_brl(totals["loss_lines_freight_cents"])],
        ["Net on those lines", format_brl(totals["loss_lines_net_cents"])],
        ["Products losing money in total", f"{len(losing_products):,} of {len(products):,} ({format_pct(len(losing_products) / len(products) * 100)})"],
        ["Categories losing money in total", f"{len(losing_categories)} of {len(categories)}"],
        ["Line items that keep less than half their price after freight", f"{len(thin):,} ({format_pct(len(thin) / len(line_items) * 100)})"],
        ["Net recovered if every losing product is priced at breakeven", format_brl(recoverable_cents)],
    ]

    worst_product_rows = []
    for product_id, row in losing_products.head(top).iterrows():
        worst_product_rows.append([
            product_id,
            str(row["category"]),
            f"{int(row['units']):,}",
            format_brl(row["avg_price_cents"]),
            format_brl(row["avg_freight_cents"]),
            format_brl(row["net_cents"]),
            format_brl(row["breakeven_price_cents"]),
            format_brl(row["target_price_cents"]),
            format_brl(row["suggested_price_cents"]),
        ])

    category_rows = []
    for name, row in worst_margin_categories.iterrows():
        category_rows.append([
            str(name),
            f"{int(row['units']):,}",
            format_brl(row["revenue_cents"]),
            format_brl(row["net_cents"]),
            format_pct(row["net_margin_pct"]),
            format_pct(row["freight_share_pct"]),
            str(row["status"]),
        ])

    month_rows = []
    for month, row in monthly.tail(12).iterrows():
        month_rows.append([
            str(month),
            f"{int(row['units']):,}",
            format_brl(row["revenue_cents"]),
            format_pct(row["net_margin_pct"]),
            format_pct(row["freight_share_pct"]),
        ])

    source_rows = []
    for entry in catalog.source.get("files", []):
        source_rows.append([entry["name"], entry["sha256"][:12]])

    audit_text = "Payments table not loaded, so the freight field was not cross-checked."
    if audit.get("available"):
        audit_text = (
            f"Across the {audit['matched_orders']:,} orders that appear in both the item table and the "
            f"payments table, the amount paid equals item price plus freight to the cent in "
            f"{format_pct(audit['matched_to_the_cent_pct'], 2)} of them. So in this dataset freight is money "
            f"the customer paid on top of the item price; it is the only cost-like figure recorded, and this "
            f"project treats it as the cost per line. The dataset does not say whether the seller absorbs the "
            f"carrier's charge or passes it on, so read net as *price after freight*, never as profit."
        )

    excluded_text = ", ".join(f"{k}: {v:,}" for k, v in catalog.excluded.items()) or "none"

    body = f"""# Margin Radar report

Real Olist data, {period}. Every number below is price minus the freight recorded
on the same line. The dataset records no purchase cost, so nothing here guesses one.

## The catalog

{_md_table(['Metric', 'Value'], headline_rows)}

## Where money is lost

{_md_table(['Finding', 'Value'], loss_rows)}

## Products that lose money

Ranked by total net. "Breakeven" is the average freight per unit, which is exactly
the price at which that unit stops losing. "Target" is the price that clears a
{format_pct(target_margin * 100, 0)} net margin; "price point" rounds it up to a .90 price.

{_md_table(['Product', 'Category', 'Units', 'Avg price', 'Avg freight', 'Net', 'Breakeven', 'Target', 'Price point'], worst_product_rows)}

## Categories

No category loses money in total. The weakest margins among categories with at
least {min_units_for_categories} units:

{_md_table(['Category', 'Units', 'Revenue', 'Net', 'Net margin', 'Freight share', 'Status'], category_rows)}

## Price points, in full

Every product flagged losing, thin or watch is in `price-guidance.csv`, with its
breakeven, its target-margin price and a retail price point. There are
{len(flagged):,} flagged products.

## Month by month

{_md_table(['Month', 'Units', 'Revenue', 'Net margin', 'Freight share'], month_rows)}

## What the cost proxy is

{audit_text}

## Reproducing this

Data files (SHA-256 prefixes):

{_md_table(['File', 'SHA-256'], source_rows)}

Excluded line items (orders that never became a sale): {excluded_text}.

```
python3 -m pip install -r requirements.txt
python3 -m margin_radar.cli demo
```

`demo` downloads the pinned files, verifies their SHA-256, and rebuilds this
report, the CSV extracts and the dashboard.
"""
    report_path = out_dir / REPORT_FILE
    report_path.write_text(body)
    return {
        "report": report_path,
        "summary": out_dir / SUMMARY_FILE,
        "products": out_dir / PRODUCTS_FILE,
        "categories": out_dir / CATEGORIES_FILE,
        "loss_lines": out_dir / LOSS_LINES_FILE,
        "guidance": out_dir / GUIDANCE_FILE,
        "totals": summary,
    }
