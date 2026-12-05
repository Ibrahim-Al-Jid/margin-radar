"""Command line entry point: `margin-radar <command>`."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from . import dashboard, fetch, losses, metrics, report
from .load import (EXCLUDED_STATUSES, ORDERS_FILE, build_line_items, load_tables,
                   read_source_manifest, verify_sources)
from .money import format_brl, format_pct

DEFAULT_DATA_DIR = Path("data")
DEFAULT_OUT_DIR = Path("reports")
PAYMENTS_FILE = "olist_order_payments_dataset.csv"


def _print_table(headers: list[str], rows: list[list[str]]) -> None:
    if not rows:
        print("  (nothing to show)")
        return
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))
    print("  " + "  ".join(h.ljust(widths[i]) for i, h in enumerate(headers)))
    print("  " + "  ".join("-" * w for w in widths))
    for row in rows:
        print("  " + "  ".join(str(c).rjust(widths[i]) if i else str(c).ljust(widths[i])
                                for i, c in enumerate(row)))


def _load(args):
    tables = load_tables(Path(args.data_dir))
    payments = Path(args.data_dir) / PAYMENTS_FILE
    if payments.exists():
        tables["order_payments"] = pd.read_csv(payments)
    drop = () if getattr(args, "include_canceled", False) else EXCLUDED_STATUSES
    catalog = build_line_items(tables, drop_statuses=drop,
                               manifest=read_source_manifest(Path(args.data_dir)))
    return tables, catalog


def _guidance(catalog, args):
    products = losses.add_price_guidance(metrics.product_table(catalog.line_items), args.target_margin)
    categories = losses.add_price_guidance(metrics.category_table(catalog.line_items), args.target_margin)
    return products, categories


def cmd_fetch(args):
    results = fetch.fetch(Path(args.data_dir), force=args.force)
    rows = [[r["name"], r["status"], r["sha256"][:12]] for r in results]
    _print_table(["file", "status", "sha256"], rows)
    if any(r["status"] == "HASH MISMATCH" for r in results):
        return 1
    return 0


def cmd_verify(args):
    checks = verify_sources(Path(args.data_dir))
    if not checks:
        print("no source.json to verify against")
        return 1
    _print_table(["file", "match", "sha256"],
                 [[c["name"], "ok" if c["ok"] else ("missing" if not c["actual"] else "MISMATCH"),
                   (c["actual"] or "")[:12]] for c in checks])
    return 0 if all(c["ok"] for c in checks) else 1


def cmd_analyze(args):
    tables, catalog = _load(args)
    result = report.build_report(catalog, Path(args.out_dir), tables,
                                 target_margin=args.target_margin, top=args.top)
    totals = result["totals"]
    print(f"line items {totals['line_items']:,}   orders {totals['orders']:,}   "
          f"products {totals['products']:,}   categories {totals['categories']:,}")
    print(f"revenue {format_brl(totals['revenue_cents'])}   freight {format_brl(totals['freight_cents'])}   "
          f"net {format_brl(totals['net_cents'])} ({format_pct(totals['net_margin_pct'])} of price)")
    print(f"lines that lose money {totals['loss_lines']:,} ({format_pct(totals['loss_lines_pct'])}), "
          f"net {format_brl(totals['loss_lines_net_cents'])}")
    print(f"products losing money {totals['loss_products']:,} of {totals['products']:,}; "
          f"recoverable at breakeven {format_brl(totals['recoverable_at_breakeven_cents'])}")
    print("written:")
    for key in ("report", "summary", "products", "categories", "loss_lines", "guidance"):
        print(f"  {result[key]}")
    return 0


def cmd_dashboard(args):
    _, catalog = _load(args)
    path = dashboard.write_dashboard(catalog, Path(args.out), target_margin=args.target_margin,
                                     loss_limit=args.loss_limit)
    print(f"dashboard written to {path} ({path.stat().st_size / 1e6:.1f} MB, open it in a browser)")
    return 0


def cmd_products(args):
    _, catalog = _load(args)
    products, _ = _guidance(catalog, args)
    table = products
    if args.status:
        table = table.loc[table["status"].isin(args.status)]
    table = table.loc[table["units"] >= args.min_units]
    if args.sort == "net":
        table = table.sort_values("net_cents")
    elif args.sort == "margin":
        table = table.sort_values("net_margin_pct")
    else:
        table = table.sort_values("revenue_cents", ascending=False)
    rows = []
    for product_id, row in table.head(args.limit).iterrows():
        rows.append([str(product_id)[:12], str(row["category"])[:28], f"{int(row['units']):,}",
                     format_brl(row["avg_price_cents"]), format_brl(row["avg_freight_cents"]),
                     format_brl(row["net_cents"]), format_pct(row["net_margin_pct"]),
                     format_brl(row["breakeven_price_cents"]), str(row["status"])])
    _print_table(["product", "category", "units", "avg price", "avg freight", "net", "margin",
                  "breakeven", "status"], rows)
    print(f"\n  {len(table):,} products in scope, showing {min(args.limit, len(table))}")
    return 0


def cmd_categories(args):
    _, catalog = _load(args)
    _, categories = _guidance(catalog, args)
    table = categories.loc[categories["units"] >= args.min_units]
    table = table.sort_values("net_margin_pct" if args.sort == "margin" else "net_cents")
    rows = []
    for name, row in table.head(args.limit).iterrows():
        rows.append([str(name)[:34], f"{int(row['units']):,}", f"{int(row['products']):,}",
                     format_brl(row["revenue_cents"]), format_brl(row["freight_cents"]),
                     format_brl(row["net_cents"]), format_pct(row["net_margin_pct"]),
                     format_pct(row["freight_share_pct"]), str(row["status"])])
    _print_table(["category", "units", "products", "revenue", "freight", "net", "net margin",
                  "freight share", "status"], rows)
    return 0


def cmd_losses(args):
    _, catalog = _load(args)
    losing = losses.loss_lines(catalog.line_items)
    rows = []
    for _, row in losing.head(args.limit).iterrows():
        rows.append([str(row["order_id"])[:10], str(row["product_id"])[:12], str(row["category"])[:24],
                     format_brl(row["price_cents"]), format_brl(row["freight_cents"]),
                     format_brl(row["net_cents"])])
    _print_table(["order", "product", "category", "price", "freight", "net"], rows)
    total = int(losing["net_cents"].sum())
    print(f"\n  {len(losing):,} losing lines, net {format_brl(total)}")
    return 0


def cmd_breakeven(args):
    _, catalog = _load(args)
    products, _ = _guidance(catalog, args)
    table = products.loc[products["net_cents"] < 0].sort_values("net_cents")
    rows = []
    for product_id, row in table.head(args.limit).iterrows():
        rows.append([str(product_id)[:12], str(row["category"])[:22], f"{int(row['units']):,}",
                     format_brl(row["avg_price_cents"]), format_brl(row["breakeven_price_cents"]),
                     format_brl(row["target_price_cents"]), format_brl(row["suggested_price_cents"]),
                     format_brl(row["suggested_gap_cents"])])
    _print_table(["product", "category", "units", "avg price", "breakeven", f"target ({format_pct(args.target_margin * 100, 0)})",
                  "price point", "raise by"], rows)
    print(f"\n  breakeven = average freight per unit; price point ends in .90 and clears the target margin")
    return 0


def cmd_demo(args):
    """One command that does the whole walk: fetch if needed, verify, analyse, dashboard."""
    checks = verify_sources(Path(args.data_dir))
    if not checks or not all(c["ok"] for c in checks):
        print("data missing or not matching the pinned hashes; downloading it")
        fetch.fetch(Path(args.data_dir))
    status = cmd_verify(args)
    if status:
        print("data does not match the pinned hashes even after downloading")
        return status
    cmd_analyze(args)
    cmd_dashboard(args)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="margin-radar",
                                     description="Where a catalog loses money, on recorded costs only.")
    parser.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p, out=True):
        p.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))
        p.add_argument("--target-margin", type=float, default=losses.DEFAULT_TARGET_MARGIN)
        p.add_argument("--include-canceled", action="store_true",
                       help="keep canceled and unavailable orders (default: drop them)")
        if out:
            p.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))

    p = sub.add_parser("fetch-data", help="download the pinned Olist CSVs")
    p.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_fetch)

    p = sub.add_parser("verify", help="check the data files against the pinned hashes")
    p.add_argument("--data-dir", default=str(DEFAULT_DATA_DIR))
    p.set_defaults(func=cmd_verify)

    p = sub.add_parser("analyze", help="write the report, the summary and the CSV extracts")
    add_common(p)
    p.add_argument("--top", type=int, default=15)
    p.set_defaults(func=cmd_analyze)

    p = sub.add_parser("dashboard", help="write the self-contained HTML page")
    add_common(p, out=False)
    p.add_argument("--out", default=str(DEFAULT_OUT_DIR / "dashboard.html"))
    p.add_argument("--loss-limit", type=int, default=300)
    p.set_defaults(func=cmd_dashboard)

    p = sub.add_parser("products", help="print the product table")
    add_common(p, out=False)
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--min-units", type=int, default=1)
    p.add_argument("--sort", choices=["net", "margin", "revenue"], default="net")
    p.add_argument("--status", nargs="*", choices=["losing", "thin", "watch", "healthy"])
    p.set_defaults(func=cmd_products)

    p = sub.add_parser("categories", help="print the category table")
    add_common(p, out=False)
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--min-units", type=int, default=50)
    p.add_argument("--sort", choices=["net", "margin"], default="margin")
    p.set_defaults(func=cmd_categories)

    p = sub.add_parser("losses", help="print the line items that lose money")
    add_common(p, out=False)
    p.add_argument("--limit", type=int, default=25)
    p.set_defaults(func=cmd_losses)

    p = sub.add_parser("breakeven", help="print the price each losing product needs")
    add_common(p, out=False)
    p.add_argument("--limit", type=int, default=25)
    p.set_defaults(func=cmd_breakeven)

    p = sub.add_parser("demo", help="verify, analyse and build the dashboard in one go")
    add_common(p)
    p.add_argument("--top", type=int, default=15)
    p.add_argument("--out", default=str(DEFAULT_OUT_DIR / "dashboard.html"))
    p.add_argument("--loss-limit", type=int, default=300)
    p.set_defaults(func=cmd_demo)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
